"""Run the signed-in marketplace against a disposable BuyIt database."""
import os
import secrets
import subprocess
import tempfile
import threading
from contextlib import ExitStack
from pathlib import Path

import run
from django.conf import settings
from django.core.management import call_command
from django.core.servers.basehttp import WSGIServer, WSGIRequestHandler, get_internal_wsgi_application
from django.test import Client

with tempfile.TemporaryDirectory(dir=run.HERE) as tmp, ExitStack() as cleanup:
    settings.SESSION_FILE_PATH = tmp
    settings.MEDIA_ROOT = Path(tmp)
    settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': tmp + '/test.sqlite3'}}
    run.django.setup()
    from django.db import connections
    cleanup.callback(connections.close_all)
    call_command('migrate', interactive=False, verbosity=0)
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from accounts.models import User
    from orders.models import Order
    from products.models import Category, Product, ProductImage
    from sellers.models import SellerProfile
    pw = secrets.token_urlsafe(20)
    buyer = User.objects.create_user('buyer', 'one@example.com', 'Aanya Singh', 'staff', password=pw)
    owner = User.objects.create_user('maker', 'two@example.com', 'Maya', 'teacher', password=pw)
    seller = SellerProfile.objects.create(user=owner, shop_name='Campus Studio')
    other = User.objects.create_user('artist', 'third@example.com', 'Zoya', 'teacher', password=pw)
    other_shop = SellerProfile.objects.create(user=other, shop_name='Art club')
    category = Category.objects.create(name='Campus collection')
    photos = run.HERE.parent / 'BuyIt/BuyIt/products/static/products'
    for name in ('strawberry', 'brownies', 'candles', 'daisy-tote'):
        product = Product.objects.create(name=name, seller=other_shop if name=='strawberry' else seller, price=129, stock=2)
        product.categories.add(category)
        photo = name + '.jpg'
        (Path(tmp) / photo).write_bytes((photos / photo).read_bytes())
        ProductImage.objects.create(product=product, image=photo)
    order = Order.objects.create(buyer=buyer, seller=seller, total_amount=129, status='ready_for_pickup')
    c = Client(HTTP_HOST='127.0.0.1')
    manager = User.objects.create_superuser('admin', 'admin@example.com', 'Shop Admin', password=pw)
    temp_user = User.objects.create_user('temp', 'temp@example.com', 'Temporary', 'staff', password=pw)
    temp_product = Product.objects.create(name='Boundary', seller=seller, price=250, stock=1)
    c.force_login(buyer)
    html = c.get('/').content
    budget = html.split(b'id="budget"')[1].split(b'id="spotlight"')[0]
    assert b'Boundary' not in budget and b'brownies' in budget
    assert b'Next shop' in html
    c.force_login(manager)
    for obj, path, off, on in [
        (temp_user, '/admin/accounts/user/', 'Deactivate', 'Reactivate'),
        (temp_product, '/admin/products/product/', 'Unlist', 'Relist'),
    ]:
        record = f'{path}{obj.pk}/'
        assert (record+'availability/').encode() in c.get(path).content
        assert c.get(record+'availability/').status_code == 200
        for action, enabled in [(off, False), (on, True)]:
            assert c.post(record+'availability/', {'action':action}).status_code == 302
            obj.refresh_from_db()
            assert obj.is_active == enabled
        assert c.get(record+'delete/').status_code == 200
        assert c.post(record+'delete/', {'post':'yes'}).status_code == 302
        assert not type(obj).objects.filter(pk=obj.pk).exists()
    assert c.get(f'/admin/accounts/user/{manager.pk}/delete/').status_code == 403
    assert c.post(f'/admin/accounts/user/{buyer.pk}/delete/', {'post':'yes'}).status_code == 200
    assert User.objects.filter(pk=buyer.pk).exists()
    print('Budget boundary, moderation, deletion confirmations and protected user tests passed')
    c.force_login(owner)
    assert b'/sellers/my-products/' in c.get('/').content
    assert order.order_number.encode() not in c.get('/').content
    for path in ['/sellers/my-products/', '/sellers/edit-profile/', '/add/', '/edit/2/']:
        assert b'class="bar"' in c.get(path).content, path
    c.force_login(buyer)
    assert order.order_number.encode() in c.get('/').content
    assert b'/sellers/become-seller/' in c.get('/').content
    for path in ['/search/?q=brownies', '/product/1/', '/sellers/become-seller/',
                 '/orders/my-orders/', '/accounts/profile/', '/accounts/dashboard/']:
        assert c.get(path).status_code == 200, path
    assert c.post('/cart/add/1/').url == '/cart/'
    assert b'Cart, 1 item' in c.get('/').content
    assert c.post('/orders/buy-now/2/').url == '/orders/checkout/2/'
    check = Client(HTTP_HOST='127.0.0.1')
    check.force_login(manager)
    assert check.post('/admin/products/product/2/delete/', {'post':'yes'}).status_code == 200
    assert Product.objects.filter(pk=2).exists()
    assert c.post('/orders/buy-now/3/').url == '/orders/checkout/3/'
    assert c.post('/orders/checkout/3/', {'delivery_method':'seller_delivery',
                  'phone':'9876543210','address':'Campus'}).url == '/payments/payment/3/'
    from payments.models import Payment
    for state in ['failed', 'success']:
        Payment.objects.create(order=order, payment_method='upi', status=state, amount=129)
        assert b'class="bar"' in c.get(f'/payments/{state}/1/').content
    with WSGIServer(('127.0.0.1', 0), WSGIRequestHandler) as server:
        server.set_app(StaticFilesHandler(get_internal_wsgi_application()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            subprocess.run(['node', str(run.HERE / 'check-campus.cjs')], check=True,
                           env={**os.environ, 'TEST_PW': pw, 'PORT': str(server.server_port)})
        finally:
            server.shutdown()
