"""把系统类页面归入「系统管理」，统计查询类页面归入「数据分析」。"""
from django.db import migrations


GROUPS = [
    # code, title, path, icon, sort_order, visible_roles
    ('data-analysis', '数据分析', '/data-analysis', 'DataAnalysis', 9,
     ['admin', 'editor', 'viewer']),
    ('system-management', '系统管理', '/system-management', 'Setting', 30,
     ['admin']),
]

CHILD_PARENTS = {
    'stats-query': 'data-analysis',
    'stats-weekly': 'data-analysis',
    'stats-monthly': 'data-analysis',
    'stats-yearly': 'data-analysis',
    'analysis': 'data-analysis',
    'persons': 'system-management',
    'accounts': 'system-management',
    'role-grants': 'system-management',
}


def apply_groups(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    group_nodes = {}

    for code, title, path, icon, sort_order, roles in GROUPS:
        menu, _ = Menu.objects.get_or_create(
            code=code,
            defaults={
                'title': title, 'path': path, 'component': 'placeholder',
                'icon': icon, 'parent': None, 'sort_order': sort_order,
                'is_active': True, 'is_external': False, 'is_action_page': False,
            },
        )
        changed = []
        for field, value in (
            ('title', title), ('path', path), ('component', 'placeholder'),
            ('icon', icon), ('parent', None), ('sort_order', sort_order),
            ('is_active', True), ('is_external', False), ('is_action_page', False),
        ):
            if getattr(menu, field) != value:
                setattr(menu, field, value)
                changed.append(field)
        if changed:
            menu.save(update_fields=changed)
        group_nodes[code] = menu

        for role in roles:
            MenuGrant.objects.update_or_create(
                role=role, menu=menu, defaults={'can_view': True},
            )
        role_choices = dict(MenuGrant._meta.get_field('role').choices)
        hidden_roles = set(role_choices) - set(roles)
        MenuGrant.objects.filter(menu=menu, role__in=hidden_roles).update(can_view=False)

    for child_code, group_code in CHILD_PARENTS.items():
        Menu.objects.filter(code=child_code).update(parent=group_nodes[group_code])

    # 菜单设计保留为一级入口，排在系统管理分组之前
    Menu.objects.filter(code='menus').update(parent=None, sort_order=29)


def remove_groups(apps, schema_editor):
    Menu = apps.get_model('menus', 'Menu')
    MenuGrant = apps.get_model('menus', 'MenuGrant')
    group_codes = [g[0] for g in GROUPS]
    Menu.objects.filter(code__in=list(CHILD_PARENTS) + ['menus']).update(parent=None)
    MenuGrant.objects.filter(menu__code__in=group_codes).delete()
    Menu.objects.filter(code__in=group_codes).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('menus', '0009_admin_action_grants'),
    ]

    operations = [
        migrations.RunPython(apply_groups, remove_groups),
    ]
