"""我的资料：标记为可操作页面，并为所有角色授予编辑权限。"""
from django.db import migrations

ROLES = ['admin', 'editor', 'viewer']


def apply(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    menu = Menu.objects.filter(code='my-profile').first()
    if not menu:
        return
    menu.is_action_page = True
    menu.save(update_fields=['is_action_page'])
    for role in ROLES:
        grant, _ = MenuGrant.objects.get_or_create(role=role, menu=menu)
        grant.can_view = True
        grant.can_edit = True
        grant.save()


def revert(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    Menu.objects.filter(code='my-profile').update(is_action_page=False)
    MenuGrant.objects.filter(menu__code='my-profile').update(can_edit=False)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0014_add_my_profile_menu'),
    ]

    operations = [
        migrations.RunPython(apply, revert),
    ]
