"""统一分类命名：一级分类全部四字，分类名只保留两字或四字。

仅改 Category 的 parent / name 字符串，账单通过外键引用分类，数据不受影响。
"""
from django.db import migrations

# (类型, 旧一级分类) -> 新一级分类（四字）
PARENT_MAP = {
    ('expense', '餐饮'): '餐饮美食',
    ('expense', '居住'): '居住物业',
    ('expense', '交通'): '交通出行',
    ('expense', '通讯'): '通讯网络',
    ('expense', '采购'): '日用采购',
    ('expense', '出游'): '出游旅行',
    ('expense', '其他'): '其他支出',
    ('income', '其他'): '其他收入',
}

# (类型, 旧分类名) -> 新分类名（两字或四字）
NAME_MAP = {
    ('expense', '拼多多'): '多多购物',
    ('income', '支付宝红包'): '支付红包',
    ('income', '拼多多红包'): '多多红包',
    ('income', '极速抖音红包'): '抖音红包',
    ('income', '番茄小说红包'): '番茄红包',
}


def rename(apps, name_map=None, parent_map=None):
    Category = apps.get_model('bills', 'Category')
    for (ctype, old_parent), new_parent in (parent_map or {}).items():
        Category.objects.filter(type=ctype, parent=old_parent).update(parent=new_parent)
    for (ctype, old_name), new_name in (name_map or {}).items():
        for cat in Category.objects.filter(type=ctype, name=old_name):
            # 避免与同账号同类型下的已有名称冲突（uniq_category_owner）
            if Category.objects.filter(owner=cat.owner, type=ctype, name=new_name).exclude(pk=cat.pk).exists():
                continue
            cat.name = new_name
            cat.save(update_fields=['name'])


def forwards(apps, schema_editor):
    rename(apps, NAME_MAP, PARENT_MAP)


def backwards(apps, schema_editor):
    rename(apps,
           {(t, v): k for (t, k), v in NAME_MAP.items()},
           {(t, v): k for (t, k), v in PARENT_MAP.items()})


class Migration(migrations.Migration):
    dependencies = [
        ('bills', '0003_bill_archived_at_bill_is_archived_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
