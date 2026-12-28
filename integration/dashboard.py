"""Integration dashboard driven by BuyIt's registered Django admin models."""
from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from accounts.views import check_current_user_eligibility
from campus import home

SECTIONS = {
    'accounts': ('Accounts', 'User StudentDetails TeacherDetails StaffDetails'),
    'products': ('Products', 'Product Category ProductImage Cart CartItem'),
    'orders': ('Orders', 'Order OrderItem Delivery'),
    'sellers': ('Sellers', 'SellerProfile'),
    'payments': ('Payments', 'Payment'),
    'auth': ('Access control', 'Group'),
}
LABELS = {
    'StudentDetails': 'Student details', 'TeacherDetails': 'Teacher details',
    'StaffDetails': 'Staff details', 'Delivery': 'Deliveries', 'Category': 'Categories',
    'SellerProfile': 'Seller profiles',
}
METRICS = [('accounts.User','Users'), ('sellers.SellerProfile','Sellers'),
           ('products.Product','Products'), ('orders.Order','Orders')]


@never_cache
def account_home(request):
    if admin.site.has_permission(request):
        if not check_current_user_eligibility(request):
            return redirect('login')
        return redirect('admin:index')
    return home(request)


@admin.site.admin_view
def admin_home(request):
    groups = admin.site.get_app_list(request)
    order = list(SECTIONS)
    groups.sort(key=lambda a: order.index(a['app_label']) if a['app_label'] in order else len(order))
    visible = {}
    for group in groups:
        group['title'], names = SECTIONS.get(group['app_label'], (group['name'], ''))
        keys = names.split()
        group['models'].sort(key=lambda m: keys.index(m['object_name']) if m['object_name'] in keys else len(keys))
        for item in group['models']:
            item['singular'] = item['model']._meta.verbose_name
            item['label'] = LABELS.get(item['object_name'], item['name'])
            if item['admin_url'] and (item['perms']['view'] or item['perms']['change']):
                visible[item['model']._meta.label] = item
    totals = []
    for key, title in METRICS:
        if key in visible:
            model = visible[key]
            count = admin.site.get_model_admin(model['model']).get_queryset(request).count()
            totals.append((title, count, model['admin_url'], key.split('.')[0]))
    recent = LogEntry.objects.filter(user_id=request.user.pk,
        content_type__model__in=[m['model']._meta.model_name for m in visible.values()]
    ).select_related('content_type').order_by('-action_time')
    actions = [entry for entry in recent[:10] if entry.content_type.model_class() in
               {m['model'] for m in visible.values()}][:5]
    return render(request, 'dashboard.html', {'groups': groups, 'totals': totals, 'actions': actions})

