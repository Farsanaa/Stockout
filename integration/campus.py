"""Signed-in marketplace. Use BuyIt's catalog, account checks and ordering models."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Case, OuterRef, Q, Subquery, Sum, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.views import check_current_user_eligibility
from products.models import CartItem, Category, Product
from sellers.models import SellerProfile


# BuyIt has flat categories. These shortcuts search existing product and category
# names without creating categories or changing any seller's listings.
GROUPS = {
    'Bags': ['Tote bags', 'Sling bags', 'Pouches'],
    'Decor': ['Candles', 'Wall art', 'Room decor'],
    'Crafts': ['Hamper', 'Bouquet', 'Pipe cleaner art', 'Crochet'],
    'Mehandi': ['Nail cone', 'Hand cone'],
    'Bakers': ['Cake', 'Brownies', 'Biscuits'],
    'Accessories': ['Anti-tarnish', 'Necklaces', 'Other accessories'],
    'Artists': ['Mehandi artists', 'Makeup artists', 'Portrait artists'],
    'Dress': ['Kurtis', 'Dresses', 'Tops', 'Ethnic wear', 'Custom stitching'],
}
ALIASES = {
    'Bakers': ['Bakery', 'Baking'], 'Mehandi': ['Mehndi', 'Henna'],
    'Decor': ['Décor'], 'Pouches': ['Pouch'], 'Dresses': ['Dress'],
    'Anti-tarnish': ['Anti tarnish'], 'Mehandi artists': ['Mehndi artist', 'Henna artist'],
}


def navigation(request):
    match = request.resolver_match
    if not match or match.namespace == 'admin' or not request.user.is_authenticated:
        return {}
    name = match.url_name
    section = 'home'
    if name in ('profile', 'edit_profile', 'change_password'):
        section = 'profile'
    elif match.namespace in ('orders', 'payments'):
        section = 'orders'
    elif name in ('become_seller', 'edit_seller_profile', 'my_products', 'add_product', 'edit_product'):
        section = 'sell'
    elif name == 'cart':
        section = 'cart'
    elif name in ('search_results', 'product_list', 'categories'):
        section = 'search'
    return {
        'active_section': section,
        'saved': request.session.get('campus_saved', []),
        'has_shop': SellerProfile.objects.filter(user=request.user).exists(),
        'shop_listings': listings().filter(seller_id=match.kwargs['pk']).select_related(
            'seller').prefetch_related('images').order_by('-created_at') if name == 'seller_profile' else None,
        'cart_count': CartItem.objects.filter(cart__user=request.user).aggregate(n=Sum('quantity'))['n'],
    }


def listings():
    return Product.objects.filter(is_active=True, status='available', stock__gt=0)


def homepage_sections(page):
    available = listings().filter(seller__is_active=True, seller__user__is_active=True)
    # Prefer other products when the newest listings already appear in Picks.
    seen = [product.pk for product in page]
    deals = available.filter(price__lt=250).select_related('seller').prefetch_related(
        'images').order_by(Case(When(pk__in=seen, then=1), default=0), 'price', 'pk')[:5]
    # Pick just one available listing per shop to illustrate its storefront.
    latest = available.filter(seller_id=OuterRef('pk')).order_by('-created_at', '-pk')
    shops = SellerProfile.objects.annotate(feature_id=Subquery(latest.values('pk')[:1])).filter(
        feature_id__isnull=False).order_by('-feature_id').values('feature_id')[:6]
    features = available.filter(pk__in=Subquery(shops)).select_related(
        'seller', 'seller__user').prefetch_related('images').order_by('-pk')
    return {'deals': sorted(deals, key=lambda p: p.price), 'features': list(features)}


def named(label):
    condition = Q()
    for word in [label, *ALIASES.get(label, [])]:
        term = word.removesuffix('s') if word not in ('Dress', 'Accessories') else word
        condition |= Q(name__icontains=term) | Q(categories__name__icontains=term,
                                                   categories__is_active=True)
    return condition


@login_required(login_url='login')
@require_POST
def save_product(request, pk):
    if not check_current_user_eligibility(request):
        return JsonResponse({'error': 'Sign in again.'}, status=403)
    get_object_or_404(listings(), pk=pk)
    saved = set(request.session.get('campus_saved', []))
    if request.POST.get('save') == '1':
        saved.add(pk)
    else:
        saved.discard(pk)
    request.session['campus_saved'] = sorted(saved)
    return JsonResponse({'saved': pk in saved})


@login_required(login_url='login')
def home(request):
    if not check_current_user_eligibility(request):
        return redirect('login')
    user = request.user
    saved = request.session.get('campus_saved', [])
    catalog = listings()
    menus = {'All': [], **GROUPS}
    categories = Category.objects.filter(is_active=True).order_by('name')
    for category in categories:
        if category.name.casefold() not in {name.casefold() for name in (*menus, 'Saved')}:
            menus[category.name] = []
    menus['Saved'] = []
    current = request.GET.get('group', 'All')
    if current not in menus:
        current = 'All'
    sub = request.GET.get('sub')
    if sub not in menus[current]:
        sub = ''
    if current == 'Saved':
        catalog = catalog.filter(pk__in=saved)
    elif current in GROUPS:
        condition = named(sub or current)
        if not sub:
            for child in menus[current]:
                condition |= named(child)
        catalog = catalog.filter(condition)
    elif current != 'All':
        catalog = catalog.filter(categories__name=current, categories__is_active=True)
    products = catalog.distinct().select_related('seller').prefetch_related('images').order_by('-created_at', '-pk')
    page = Paginator(products, 12).get_page(request.GET.get('page'))
    pickup = user.orders.filter(Q(status='ready_for_pickup') |
                                Q(delivery__status='ready_for_pickup')).exclude(
        status__in=['cancelled', 'delivered']).select_related('delivery', 'seller').order_by('-updated_at').first()
    return render(request, 'campus/home.html', {
        'greeting': (user.full_name or user.user_id).split()[0],
        'menus': menus, 'current': current, 'sub': sub, 'saved': saved,
        'page': page,
        **(homepage_sections(page) if current == 'All' and page.number == 1 else {}),
        'pickup': pickup,
    })
