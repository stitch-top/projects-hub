"""标记有增删改功能的菜单为「可操作页面」，供角色授权页按数据分组。"""
from django.db import migrations


# 这些页面的按钮有新增/编辑/删除，角色授权需要分配增删改权限
ACTION_CODES = ['bills', 'categories', 'accounts', 'persons', 'menus', 'role-grants']


def mark_action_pages(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    Menu.objects.filter(code__in=ACTION_CODES).update(is_action_page=True)
    Menu.objects.exclude(code__in=ACTION_CODES).update(is_action_page=False)


def unmark_action_pages(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    Menu.objects.all().update(is_action_page=False)


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0007_menu_is_action_page'),
    ]

    operations = [
        migrations.RunPython(mark_action_pages, unmark_action_pages),
    ]
