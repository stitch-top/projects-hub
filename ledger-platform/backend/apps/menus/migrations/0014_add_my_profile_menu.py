"""在系统管理下新增「我的资料」，并让所有角色都能看到该分组入口。"""
from django.db import migrations

ROLES = ['admin', 'editor', 'viewer']


def apply_menu(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    group = Menu.objects.filter(code='system-management').first()
    if not group:
        return
    menu, _ = Menu.objects.get_or_create(
        code='my-profile',
        defaults={
            'title': '我的资料', 'path': '/my-profile', 'component': 'my-profile',
            'icon': 'UserFilled', 'parent': group, 'sort_order': 34,
            'is_active': True, 'is_external': False, 'is_action_page': False,
        },
    )
    changed = []
    for field, value in (('title', '我的资料'), ('path', '/my-profile'),
                         ('component', 'my-profile'), ('icon', 'UserFilled'),
                         ('parent', group), ('sort_order', 34), ('is_active', True),
                         ('is_action_page', False)):
        if getattr(menu, field) != value:
            setattr(menu, field, value)
            changed.append(field)
    if changed:
        menu.save(update_fields=changed)

    for role in ROLES:
        MenuGrant.objects.update_or_create(role=role, menu=group, defaults={'can_view': True})
        MenuGrant.objects.update_or_create(role=role, menu=menu, defaults={'can_view': True})


def remove_menu(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    MenuGrant.objects.filter(menu__code='my-profile').delete()
    Menu.objects.filter(code='my-profile').delete()
    group = Menu.objects.filter(code='system-management').first()
    if group:
        MenuGrant.objects.filter(menu=group, role__in=['editor', 'viewer']).update(can_view=False)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0013_add_my_profile_component'),
    ]

    operations = [
        migrations.RunPython(apply_menu, remove_menu),
    ]
