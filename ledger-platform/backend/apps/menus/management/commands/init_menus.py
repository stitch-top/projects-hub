"""初始化默认功能菜单与角色授权（幂等）。"""
from django.core.management.base import BaseCommand

from apps.menus.models import Menu, MenuGrant

# (code, title, path, component, icon, sort, roles, is_action_page, parent_code)
# parent_code 为 None 时是一级菜单；有值时挂在对应分组下，形成两级侧边栏。
DEFAULT_MENUS = [
    ('dashboard', '首页概览', '/dashboard', 'dashboard', '', 1, ['admin', 'editor'], False, None),
    ('bills', '账单管理', '/bills', 'bills', 'Tickets', 2, ['admin', 'editor'], True, None),
    ('categories', '账单分类', '/categories', 'categories', 'Files', 3, ['admin', 'editor'], True, None),
    ('data-analysis', '数据分析', '/data-analysis', 'placeholder', 'DataAnalysis', 9,
     ['admin', 'editor'], False, None),
    ('stats-query', '查询统计', '/stats-query', 'stats-query', 'TrendCharts', 10,
     ['admin', 'editor'], False, 'data-analysis'),
    ('stats-weekly', '每周汇总', '/stats-weekly', 'stats-weekly', 'Calendar', 11,
     ['admin', 'editor'], False, 'data-analysis'),
    ('stats-monthly', '每月汇总', '/stats-monthly', 'stats-monthly', 'DataBoard', 12,
     ['admin', 'editor'], False, 'data-analysis'),
    ('stats-yearly', '每年汇总', '/stats-yearly', 'stats-yearly', 'Clock', 13,
     ['admin', 'editor'], False, 'data-analysis'),
    ('analysis', '消费分析', '/analysis', 'analysis', 'MagicStick', 14,
     ['admin', 'editor'], False, 'data-analysis'),
    ('menus', '菜单设计', '/menus', 'menus', 'Setting', 29, ['admin'], True, None),
    ('system-management', '系统管理', '/system-management', 'placeholder', 'Tools', 30,
     ['admin', 'editor'], False, None),
    ('persons', '人员管理', '/persons', 'persons', 'User', 31, ['admin'], True, 'system-management'),
    ('accounts', '账号授权', '/accounts', 'accounts', 'Key', 32, ['admin'], True, 'system-management'),
    ('role-grants', '角色授权', '/role-grants', 'role-grants', 'Lock', 33, ['admin'], True, 'system-management'),
    ('my-profile', '我的资料', '/my-profile', 'my-profile', 'UserFilled', 34,
     ['admin', 'editor'], True, 'system-management'),
]


class Command(BaseCommand):
    help = '初始化默认菜单及角色授权，重复执行不产生重复数据'

    def handle(self, *args, **opts):
        created = 0
        # 先建分组，再建子菜单，避免 parent 还未创建
        for code, title, path, component, icon, sort, roles, is_action_page, parent_code in DEFAULT_MENUS:
            parent = Menu.objects.filter(code=parent_code).first() if parent_code else None
            menu, made = Menu.objects.get_or_create(
                code=code,
                defaults={'title': title, 'path': path, 'component': component,
                          'icon': icon, 'sort_order': sort, 'is_active': True,
                          'is_action_page': is_action_page, 'parent': parent},
            )
            # 已存在的菜单同步分组、排序与分类标记，保证幂等更新
            changed = []
            if menu.parent_id != (parent.id if parent else None):
                menu.parent = parent
                changed.append('parent')
            if menu.sort_order != sort:
                menu.sort_order = sort
                changed.append('sort_order')
            if menu.icon != icon:
                menu.icon = icon
                changed.append('icon')
            if menu.is_action_page != is_action_page:
                menu.is_action_page = is_action_page
                changed.append('is_action_page')
            if changed:
                menu.save(update_fields=changed)
            created += int(made)
            for role in roles:
                grant, _ = MenuGrant.objects.get_or_create(role=role, menu=menu)
                grant.can_view = True
                if role in ('admin', 'editor') and code in ('bills', 'categories'):
                    grant.can_create = True
                    grant.can_edit = True
                    grant.can_delete = True
                if role == 'admin' and code in ('persons', 'accounts', 'menus', 'role-grants'):
                    grant.can_create = True
                    grant.can_edit = True
                    grant.can_delete = True
                # 我的资料是本人自助维护页面，所有角色都应具备编辑权限
                if code == 'my-profile':
                    grant.can_edit = True
                grant.save()
            # 分组只对指定角色可见，避免其他角色看到空分组
            hidden_roles = set(dict(MenuGrant.ROLE_CHOICES)) - set(roles)
            MenuGrant.objects.filter(menu=menu, role__in=hidden_roles).update(can_view=False)
        # 已下线的「只读用户」角色授权一律清理，避免残留脏数据
        MenuGrant.objects.filter(role='viewer').delete()
        # 平台管理员权限恒定全开：所有菜单的 admin 授权强制四项全开，取消无效
        MenuGrant.objects.filter(role='admin').update(
            can_view=True, can_create=True, can_edit=True, can_delete=True)
        self.stdout.write(self.style.SUCCESS(f'默认菜单初始化完成（新建 {created} 条），授权已写入'))
