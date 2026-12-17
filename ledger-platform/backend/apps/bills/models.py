"""账单、分类、渠道模型。

分类 category 回答"钱花在什么用途"，渠道 channel 回答"在哪个平台/账户发生的"，
两个维度独立，便于交叉统计。
"""
from django.conf import settings
from django.db import models


class Category(models.Model):
    TYPE_CHOICES = (('expense', '支出'), ('income', '收入'))
    name = models.CharField('分类名称', max_length=40)
    type = models.CharField('类型', max_length=10, choices=TYPE_CHOICES)
    parent = models.CharField('一级分类', max_length=40, blank=True, default='')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name='categories',
                              verbose_name='所属账号', help_text='为空表示系统内置')
    sort_order = models.IntegerField('排序', default=0)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = '账单分类'
        verbose_name_plural = '账单分类'
        ordering = ['sort_order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name', 'type'], name='uniq_category_owner')
        ]

    def __str__(self):
        return f'{self.name}（{self.get_type_display()}）'


class Channel(models.Model):
    """渠道：人民币、零钱通、支付宝、余额宝、银行卡等，或自定义渠道。"""
    name = models.CharField('渠道名称', max_length=40)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name='channels',
                              verbose_name='所属账号', help_text='为空表示系统内置')
    sort_order = models.IntegerField('排序', default=0)
    is_active = models.BooleanField('启用', default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = '交易渠道'
        verbose_name_plural = '交易渠道'
        ordering = ['sort_order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='uniq_channel_owner')
        ]

    def __str__(self):
        return self.name


class Bill(models.Model):
    TYPE_CHOICES = (('expense', '支出'), ('income', '收入'))
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='bills', verbose_name='归属账号')
    type = models.CharField('类型', max_length=10, choices=TYPE_CHOICES)
    amount = models.DecimalField('金额', max_digits=12, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='bills',
                                 verbose_name='分类')
    channel = models.ForeignKey(Channel, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name='bills', verbose_name='渠道')
    bill_date = models.DateField('账单日期')
    note = models.TextField('备注', blank=True, default='')
    is_archived = models.BooleanField('已归档', default=False)
    archived_at = models.DateTimeField('归档时间', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '账单'
        verbose_name_plural = '账单'
        ordering = ['-bill_date', '-id']
        indexes = [
            models.Index(fields=['owner', 'bill_date']),
            models.Index(fields=['owner', 'type']),
            models.Index(fields=['owner', 'category']),
            models.Index(fields=['owner', 'is_archived']),
        ]

    def __str__(self):
        return f'{self.bill_date} {self.get_type_display()} {self.amount}'
