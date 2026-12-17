"""为二级菜单补齐图标，并区分分组与管理入口图标。"""
from django.db import migrations

# code -> (new_icon, old_icon_for_reverse)
ICONS = {
    'data-analysis': ('DataAnalysis', 'DataAnalysis'),
    'stats-query': ('TrendCharts', 'TrendCharts'),
    'stats-weekly': ('Calendar', ''),
    'stats-monthly': ('Date', ''),
    'stats-yearly': ('Clock', ''),
    'analysis': ('MagicStick', 'MagicStick'),
    'menus': ('Setting', 'Setting'),
    'system-management': ('Tools', 'Setting'),
    'persons': ('User', 'User'),
    'accounts': ('Key', 'User'),
    'role-grants': ('Lock', 'Lock'),
}


def apply_icons(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    for code, (icon, _) in ICONS.items():
        Menu.objects.filter(code=code).update(icon=icon)


def restore_icons(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    for code, (_, old_icon) in ICONS.items():
        Menu.objects.filter(code=code).update(icon=old_icon)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0010_group_menus'),
    ]

    operations = [
        migrations.RunPython(apply_icons, restore_icons),
    ]
