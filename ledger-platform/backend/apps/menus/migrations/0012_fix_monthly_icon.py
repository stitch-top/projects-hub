"""修正「每月汇总」图标：Date 不是 Element Plus 图标，改用 DataBoard。"""
from django.db import migrations


def apply_icon(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    Menu.objects.filter(code='stats-monthly').update(icon='DataBoard')


def restore_icon(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    Menu.objects.filter(code='stats-monthly').update(icon='Date')


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0011_menu_child_icons'),
    ]

    operations = [
        migrations.RunPython(apply_icon, restore_icon),
    ]
