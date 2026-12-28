from django import template
from django.contrib import admin
from dashboard import SECTIONS, LABELS

register = template.Library()


@register.filter
def bag_total(groups):
    return sum(group['total'] for group in groups)


@register.filter
def line_total(item):
    return item.product.price * item.quantity


@register.simple_tag(takes_context=True)
def sidebar_sections(context):
    request = context['request']
    apps = context.get('groups') or context.get('available_apps')
    if apps is None:
        apps = admin.site.get_app_list(request)
    by_key = {app['app_label']: app for app in apps}
    links = []
    for key, (label, names) in SECTIONS.items():
        if key not in by_key:
            continue
        app = by_key[key]
        pages = []
        keys = names.split()
        for item in sorted(app['models'], key=lambda m: keys.index(m['object_name']) if m['object_name'] in keys else len(keys)):
            url = item['admin_url']
            pages.append({
                'name': LABELS.get(item['object_name'], item['name']),
                'url': url, 'add': item['add_url'],
                'singular': item['model']._meta.verbose_name,
                'current': url and request.path.startswith(url),
            })
        links.append((key, label, pages, request.path.startswith(app['app_url'])))
    return links
