"""补齐平台管理员对所有可操作页面的增/改/删授权，保证授权配置与实际功能一致。"""
from django.db import migrations

ACTION_CODES = ['bills', 'categories', 'accounts', 'persons', 'menus', 'role-grants']


def grant_admin_actions(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    for m in Menu.objects.filter(code__in=ACTION_CODES):
        MenuGrant.objects.update_or_create(
            role='admin', menu=m,
            defaults={'can_view': True, 'can_create': True,
                      'can_edit': True, 'can_delete': True},
        )


def revoke_admin_actions(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    MenuGrant.objects.filter(role='admin', menu__code__in=ACTION_CODES).update(
        can_create=False, can_edit=False, can_delete=False)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0008_mark_action_pages'),
    ]

    operations = [
        migrations.RunPython(grant_admin_actions, revoke_admin_actions),
    ]
