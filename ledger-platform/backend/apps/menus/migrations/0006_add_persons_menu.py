"""新增「人员管理」菜单，并给平台管理员授权。"""
from django.db import migrations


def add_persons_menu(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')

    # 让新菜单排在「账号授权」之前
    Menu.objects.filter(code='accounts').update(sort_order=32)
    Menu.objects.filter(code='role-grants').update(sort_order=33)

    menu, _ = Menu.objects.get_or_create(
        code='persons',
        defaults={
            'title': '人员管理',
            'path': '/persons',
            'component': 'persons',
            'icon': 'User',
            'sort_order': 31,
            'is_active': True,
            'is_external': False,
            'remark': '维护账号对应的人员档案',
        },
    )
    MenuGrant.objects.update_or_create(
        role='admin', menu=menu,
        defaults={
            'can_view': True, 'can_create': True,
            'can_edit': True, 'can_delete': False,
        },
    )


def remove_persons_menu(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    Menu.objects.filter(code='persons').delete()
    Menu.objects.filter(code='accounts').update(sort_order=31)
    Menu.objects.filter(code='role-grants').update(sort_order=32)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0005_alter_menu_component'),
    ]

    operations = [
        migrations.RunPython(add_persons_menu, remove_persons_menu),
    ]
