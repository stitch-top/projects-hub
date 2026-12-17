"""动态功能菜单与角色授权。

Menu 存菜单元数据（名称、路径、图标、排序、父级、是否启用）。
MenuGrant 决定每个角色对该菜单的可见性与增/改/删操作权限。
管理员在后台改动后，前端下次加载即可看到新菜单与新权限。
"""
from django.db import models


class Menu(models.Model):
    COMPONENT_CHOICES = (
        ('dashboard', '首页概览'),
        ('bills', '账单管理'),
        ('categories', '账单分类'),
        ('stats-query', '查询统计'),
        ('stats-weekly', '每周汇总'),
        ('stats-monthly', '每月汇总'),
        ('stats-yearly', '每年汇总'),
        ('analysis', '消费分析'),
        ('accounts', '账号授权'),
        ('persons', '人员管理'),
        ('menus', '菜单设计'),
        ('role-grants', '角色授权'),
        ('my-profile', '我的资料'),
        ('placeholder', '占位页面（自定义）'),
    )
    title = models.CharField('菜单名称', max_length=40)
    code = models.CharField('菜单编码', max_length=60, unique=True)
    path = models.CharField('前端路由', max_length=120, help_text='如 /bills；自定义页面用 /custom/xxx')
    component = models.CharField('对应页面', max_length=40, choices=COMPONENT_CHOICES, default='placeholder')
    icon = models.CharField('图标名', max_length=40, blank=True, default='')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE,
                               related_name='children', verbose_name='上级菜单')
    sort_order = models.IntegerField('排序', default=0)
    is_active = models.BooleanField('启用', default=True)
    is_external = models.BooleanField('外部链接', default=False)
    is_action_page = models.BooleanField(
        '可操作页面', default=False,
        help_text='勾选后，角色授权页会显示新增/编辑/删除授权列；只读展示页面不勾选')

    remark = models.CharField('备注', max_length=120, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = '功能菜单'
        verbose_name_plural = '功能菜单'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.title


class MenuGrant(models.Model):
    ROLE_CHOICES = (
        ('admin', '平台管理员'),
        ('editor', '账单操作员'),
    )
    role = models.CharField('角色', max_length=16, choices=ROLE_CHOICES)
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name='grants', verbose_name='菜单')
    can_view = models.BooleanField('可查看', default=False)
    can_create = models.BooleanField('可新增', default=False)
    can_edit = models.BooleanField('可编辑', default=False)
    can_delete = models.BooleanField('可删除', default=False)

    class Meta:
        verbose_name = '菜单授权'
        verbose_name_plural = '菜单授权'
        constraints = [models.UniqueConstraint(fields=['role', 'menu'], name='uniq_role_menu')]

    def __str__(self):
        return f'{self.get_role_display()} - {self.menu.title}'
