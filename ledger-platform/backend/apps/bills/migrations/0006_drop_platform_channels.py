"""精简交易渠道：移除朴朴及之后的电商/平台渠道，剩余支付渠道名称统一三字。

- 删除：朴朴、淘宝、天猫、京东、抖音、美团、拼多多（仅系统内置）
- 改名：现金 -> 现金支付，微信 -> 微信支付（其余 支付宝/余额宝/银行卡 本就三字）
- Bill.channel 为 SET_NULL，删除渠道时关联账单的渠道自动置空，
  统计 by_channel 会归入「未指定」；金额、收支、结余不受影响。
- backwards 会重建渠道并按下表恢复账单关联。
"""
from django.db import migrations

# 被删除渠道及其原排序（用于回滚重建）
RESTORE_CHANNELS = [
    ('朴朴', 10), ('淘宝', 11), ('天猫', 12), ('京东', 13),
    ('抖音', 14), ('美团', 15), ('拼多多', 16),
]
DROP_NAMES = [name for name, _ in RESTORE_CHANNELS]

# 统一三字：旧名 -> 新名
NAME_MAP = {'现金': '现金支付', '微信': '微信支付'}

# 回滚用：受删除影响、渠道被置空的账单 -> 原渠道名
BILL_CHANNEL_BACKUP = {
    532: '淘宝', 531: '抖音', 423: '美团', 414: '淘宝', 406: '朴朴',
}


def forwards(apps, schema_editor):
    Channel = apps.get_model('bills', 'Channel')
    Channel.objects.filter(owner__isnull=True, name__in=DROP_NAMES).delete()
    for old, new in NAME_MAP.items():
        Channel.objects.filter(owner__isnull=True, name=old).update(name=new)


def backwards(apps, schema_editor):
    Channel = apps.get_model('bills', 'Channel')
    Bill = apps.get_model('bills', 'Bill')
    for old, new in NAME_MAP.items():
        Channel.objects.filter(owner__isnull=True, name=new).update(name=old)
    created = {}
    for name, order in RESTORE_CHANNELS:
        ch, _ = Channel.objects.get_or_create(
            owner=None, name=name,
            defaults={'sort_order': order, 'is_active': True})
        created[name] = ch
    for bill_id, name in BILL_CHANNEL_BACKUP.items():
        Bill.objects.filter(pk=bill_id, channel__isnull=True).update(channel=created[name])


class Migration(migrations.Migration):
    dependencies = [
        ('bills', '0005_unify_category_names_4char'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
