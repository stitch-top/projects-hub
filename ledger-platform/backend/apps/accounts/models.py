"""账号模型：平台账号、角色、登录策略与登录会话。

角色 role:
- admin     平台管理员：账号管理、授权、全局统计、全部账单
- editor    账单操作员：本人新增账单增删改查 + 本人统计
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class UserProfile(AbstractUser):
    ROLE_CHOICES = (
        ('admin', '平台管理员'),
        ('editor', '账单操作员'),
    )
    role = models.CharField('角色', max_length=16, choices=ROLE_CHOICES, default='editor')
    phone = models.CharField('手机号', max_length=20, blank=True, default='')
    must_set_password = models.BooleanField('待设置初始密码', default=False)
    activation_code = models.CharField('首次登录激活码', max_length=64, blank=True, default='')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    # 人员档案（与账号一对一，人员管理页维护）
    GENDER_CHOICES = (
        ('male', '男'),
        ('female', '女'),
        ('other', '其他'),
    )
    EDUCATION_CHOICES = (
        ('doctor', '博士'),
        ('master', '硕士'),
        ('bachelor', '本科'),
        ('college', '大专'),
        ('highschool', '高中'),
        ('other', '其他'),
    )
    real_name = models.CharField('姓名', max_length=50, blank=True, default='')
    gender = models.CharField('性别', max_length=10, choices=GENDER_CHOICES, blank=True, default='')
    birth_date = models.DateField('出生日期', null=True, blank=True)
    ethnicity = models.CharField('民族', max_length=30, blank=True, default='')
    native_place = models.CharField('籍贯', max_length=100, blank=True, default='')
    school = models.CharField('毕业院校', max_length=100, blank=True, default='')
    major = models.CharField('主修专业', max_length=100, blank=True, default='')
    education_level = models.CharField('教育程度', max_length=20, choices=EDUCATION_CHOICES, blank=True, default='')
    remark = models.CharField('备注', max_length=200, blank=True, default='')

    # 头像：系统预设 / 本地上传 / 外部链接
    AVATAR_TYPE_CHOICES = (
        ('system', '系统头像'),
        ('upload', '头像上传'),
        ('link', '头像链接'),
    )
    SYSTEM_AVATARS = (
        ('avatar-1', '头像 1'),
        ('avatar-2', '头像 2'),
        ('avatar-3', '头像 3'),
        ('avatar-4', '头像 4'),
        ('avatar-5', '头像 5'),
        ('avatar-6', '头像 6'),
    )
    avatar_type = models.CharField('头像方式', max_length=10, choices=AVATAR_TYPE_CHOICES,
                                   default='system')
    system_avatar = models.CharField('系统头像', max_length=40, default='avatar-1')
    avatar = models.ImageField('上传头像', upload_to='avatars/', blank=True, default='')
    avatar_link = models.URLField('头像链接', max_length=500, blank=True, default='')

    # 登录行为记录
    login_count = models.PositiveIntegerField('累计登录次数', default=0)
    last_login_at = models.DateTimeField('最近登录时间', null=True, blank=True)
    last_login_ip = models.CharField('最近登录IP', max_length=64, blank=True, default='')
    last_logout_at = models.DateTimeField('最近退出时间', null=True, blank=True)
    last_seen_at = models.DateTimeField('最近活跃时间', null=True, blank=True)

    # 登录策略：0 表示不限制
    max_login_count = models.PositiveIntegerField('累计登录次数上限', default=0)
    max_concurrent_sessions = models.PositiveIntegerField('最大在线会话数', default=0)
    single_session = models.BooleanField('仅允许单点登录', default=False)
    allowed_login_start = models.TimeField('允许登录开始时间', null=True, blank=True)
    allowed_login_end = models.TimeField('允许登录结束时间', null=True, blank=True)
    ip_whitelist = models.TextField('IP白名单', blank=True, default='')
    ip_blacklist = models.TextField('IP黑名单', blank=True, default='')

    # 强制下线计数：递增后所有旧 token 立即失效
    token_version = models.PositiveIntegerField('令牌版本', default=1)

    class Meta:
        verbose_name = '平台账号'
        verbose_name_plural = '平台账号'

    def __str__(self):
        return f'{self.username}（{self.get_role_display()}）'


class LoginSession(models.Model):
    """一次成功的登录会话，用于并发限制、单点登录与在线状态。"""
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='login_sessions')
    sid = models.CharField('会话标识', max_length=64, unique=True, db_index=True)
    ip = models.CharField('登录IP', max_length=64, blank=True, default='')
    user_agent = models.CharField('客户端', max_length=255, blank=True, default='')
    login_at = models.DateTimeField('登录时间', auto_now_add=True)
    last_seen_at = models.DateTimeField('最后活跃时间', auto_now_add=True)
    logout_at = models.DateTimeField('退出时间', null=True, blank=True)
    is_online = models.BooleanField('是否在线', default=True)
    revoked = models.BooleanField('是否已强制下线', default=False)

    class Meta:
        verbose_name = '登录会话'
        verbose_name_plural = '登录会话'
        ordering = ['-login_at']

    def __str__(self):
        return f'{self.user.username} @ {self.ip or "-"}'
