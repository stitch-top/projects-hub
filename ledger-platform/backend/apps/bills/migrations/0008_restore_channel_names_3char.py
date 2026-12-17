"""交易渠道名称与内置目录对齐：恢复三字常用名称。

两字简称（现金 / 微信 / 支付 / 余额 / 银行）
  -> 人民币 / 零钱通 / 支付宝 / 余额宝 / 银行卡

Bill 通过外键引用 Channel，仅改名称字符串，账单数据与统计金额不受影响。
已按最终名称改好（或用户自定义名称）的渠道不会被覆盖。
"""
from django.db import migrations

NAME_MAP = {
    '现金': '人民币', '微信': '零钱通', '支付': '支付宝',
    '余额': '余额宝', '银行': '银行卡',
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
        ('bills', '0007_unify_channel_names_2char'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
