"""统一分类命名：分类名（二级）全部四字，与一级分类的四字规范对齐。

构词规则（每组统一后缀，保留原词可识别性）：
  餐饮美食 / 居住物业 / 交通出行 / 通讯网络 -> XX费用
  日用采购 -> XX购物        出游旅行 -> XX消费
  其他支出 -> XX支出        主业收入 / 副业收入 / 资金往来 -> XX收入
  理财收益 -> XX收益        平台收益 -> XX红包（原本已是四字，保持不变）

仅改 Category.name 字符串，账单通过外键引用分类，数据不受影响。
"""
from django.db import migrations

# (类型, 旧分类名) -> 新分类名（统一四字）
NAME_MAP = {
    # 餐饮美食
    ('expense', '早餐'): '早餐费用', ('expense', '午餐'): '午餐费用',
    ('expense', '晚餐'): '晚餐费用', ('expense', '夜宵'): '夜宵费用',
    # 居住物业
    ('expense', '房租'): '房租费用', ('expense', '水费'): '用水费用',
    ('expense', '电费'): '用电费用', ('expense', '燃气'): '燃气费用',
    ('expense', '物业'): '物业费用',
    # 交通出行
    ('expense', '加油'): '加油费用', ('expense', '停车'): '停车费用',
    ('expense', '地铁'): '地铁费用', ('expense', '公交'): '公交费用',
    ('expense', '打车'): '打车费用',
    # 通讯网络
    ('expense', '电话'): '电话费用', ('expense', '宽带'): '宽带费用',
    ('expense', '银行'): '银行费用',
    # 日用采购
    ('expense', '朴朴'): '朴朴购物', ('expense', '京东'): '京东购物',
    ('expense', '淘宝'): '淘宝购物', ('expense', '天猫'): '天猫购物',
    ('expense', '抖音'): '抖音购物', ('expense', '美团'): '美团购物',
    ('expense', '超市'): '超市购物',
    # 出游旅行
    ('expense', '出游'): '出游消费', ('expense', '旅游'): '旅游消费',
    ('expense', '门票'): '门票消费', ('expense', '车票'): '车票消费',
    ('expense', '饭钱'): '餐饮消费',
    # 其他支出
    ('expense', '会员'): '会员支出', ('expense', '红包'): '红包支出',
    # 主业收入
    ('income', '工资'): '工资收入', ('income', '奖金'): '奖金收入',
    ('income', '存款'): '存款收入',
    # 副业收入
    ('income', '接单'): '接单收入', ('income', '兼职'): '兼职收入',
    # 资金往来
    ('income', '转账'): '转账收入', ('income', '报销'): '报销收入',
    ('income', '退款'): '退款收入',
    # 理财收益
    ('income', '利息'): '利息收益', ('income', '基金'): '基金收益',
}


def rename(apps, name_map):
    Category = apps.get_model('bills', 'Category')
    for (ctype, old_name), new_name in name_map.items():
        for cat in Category.objects.filter(type=ctype, name=old_name):
            # 避免与同账号同类型下的已有名称冲突（uniq_category_owner）
            if Category.objects.filter(owner=cat.owner, type=ctype, name=new_name).exclude(pk=cat.pk).exists():
                continue
            cat.name = new_name
            cat.save(update_fields=['name'])


def forwards(apps, schema_editor):
    rename(apps, NAME_MAP)


def backwards(apps, schema_editor):
    rename(apps, {(t, v): k for (t, k), v in NAME_MAP.items()})


class Migration(migrations.Migration):
    dependencies = [
        ('bills', '0004_unify_category_names'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
