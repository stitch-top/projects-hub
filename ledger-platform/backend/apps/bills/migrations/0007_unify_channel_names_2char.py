"""统一交易渠道名称字数：全部两字（常用简称，无生造词）。

现金支付 / 微信支付 / 支付宝 / 余额宝 / 银行卡
  -> 现金 / 微信 / 支付 / 余额 / 银行

Bill 通过外键引用 Channel，仅改名称字符串，账单数据与统计金额不受影响。
"""
from django.db import migrations

NAME_MAP = {
    '现金支付': '现金', '微信支付': '微信', '支付宝': '支付',
    '余额宝': '余额', '银行卡': '银行',
}


def rename(apps, name_map):
    Channel = apps.get_model('bills', 'Channel')
    for old, new in name_map.items():
        for ch in Channel.objects.filter(owner__isnull=True, name=old):
            if Channel.objects.filter(owner=ch.owner, name=new).exclude(pk=ch.pk).exists():
                continue
            ch.name = new
            ch.save(update_fields=['name'])


def forwards(apps, schema_editor):
    rename(apps, NAME_MAP)


def backwards(apps, schema_editor):
    rename(apps, {v: k for k, v in NAME_MAP.items()})


class Migration(migrations.Migration):
    dependencies = [
        ('bills', '0006_drop_platform_channels'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
