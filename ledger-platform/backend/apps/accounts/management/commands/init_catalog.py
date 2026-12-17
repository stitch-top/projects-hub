"""初始化系统内置分类与渠道（幂等，重复执行不会重复插入）。"""
from django.core.management.base import BaseCommand

from apps.accounts.models import UserProfile
from apps.bills.models import Category, Channel

# (名称, 类型, 一级分类, 排序)
# 命名规范：一级分类与分类名统一四字；每组统一后缀，保证列表与下拉齐整。
CATEGORIES = [
    ('早餐费用', 'expense', '餐饮美食', 1), ('午餐费用', 'expense', '餐饮美食', 2),
    ('晚餐费用', 'expense', '餐饮美食', 3), ('夜宵费用', 'expense', '餐饮美食', 4),
    ('外卖费用', 'expense', '餐饮美食', 5), ('聚餐费用', 'expense', '餐饮美食', 6),
    ('房租费用', 'expense', '居住物业', 10), ('用水费用', 'expense', '居住物业', 11),
    ('用电费用', 'expense', '居住物业', 12), ('燃气费用', 'expense', '居住物业', 13),
    ('物业费用', 'expense', '居住物业', 14),
    ('通行费用', 'expense', '交通出行', 20), ('加油费用', 'expense', '交通出行', 21),
    ('停车费用', 'expense', '交通出行', 22), ('公交费用', 'expense', '交通出行', 23),
    ('打车费用', 'expense', '交通出行', 24),
    ('电话费用', 'expense', '通讯网络', 30), ('宽带费用', 'expense', '通讯网络', 31),
    ('朴朴购物', 'expense', '日用采购', 40), ('京东购物', 'expense', '日用采购', 41),
    ('淘宝购物', 'expense', '日用采购', 42), ('天猫购物', 'expense', '日用采购', 43),
    ('多多购物', 'expense', '日用采购', 44), ('超市购物', 'expense', '日用采购', 45),
    ('出游消费', 'expense', '出游旅行', 50), ('旅游消费', 'expense', '出游旅行', 51),
    ('门票消费', 'expense', '出游旅行', 52),
    ('医疗支出', 'expense', '其他支出', 60), ('礼金支出', 'expense', '其他支出', 61),
    ('会员支出', 'expense', '其他支出', 62), ('其他支出', 'expense', '其他支出', 63),
    ('工资收入', 'income', '主业收入', 1), ('奖金收入', 'income', '主业收入', 2),
    ('接单收入', 'income', '副业收入', 10), ('兼职收入', 'income', '副业收入', 11),
    ('抖音红包', 'income', '平台收益', 20), ('多多红包', 'income', '平台收益', 21),
    ('返现红包', 'income', '平台收益', 22),
    ('转账收入', 'income', '资金往来', 30), ('报销收入', 'income', '资金往来', 31),
    ('退款收入', 'income', '资金往来', 32),
    ('利息收益', 'income', '理财收益', 40), ('基金收益', 'income', '理财收益', 41),
    ('其他收入', 'income', '其他收入', 50),
]

# (渠道名称, 排序)
# 内置渠道沿用三字常用名称，仅保留支付工具，不再收录电商/平台渠道。
CHANNELS = [('人民币', 1), ('零钱通', 2), ('支付宝', 3),
            ('余额宝', 4), ('银行卡', 5)]


class Command(BaseCommand):
    help = '初始化系统内置分类与渠道'

    def handle(self, *args, **opts):
        # 按「位置」(类型, 排序) 判断，而不是按名称。
        # 这样用户把内置分类改名后，原名不在 CATEGORIES 常量里时会重新生成的问题就不会发生：
        # 只要该位置已有内置分类（无论叫什么名字），就视为已初始化并跳过。
        cat_positions = {
            (c['type'], c['sort_order'])
            for c in Category.objects.filter(owner=None).values('type', 'sort_order')
        }
        n_cat = 0
        for name, ctype, parent, order in CATEGORIES:
            pos = (ctype, order)
            if pos in cat_positions:
                continue
            Category.objects.create(owner=None, name=name, type=ctype,
                                    parent=parent, sort_order=order)
            cat_positions.add(pos)
            n_cat += 1

        ch_positions = {
            c['sort_order'] for c in Channel.objects.filter(owner=None).values('sort_order')
        }
        n_ch = 0
        for name, order in CHANNELS:
            if order in ch_positions:
                continue
            Channel.objects.create(owner=None, name=name, sort_order=order)
            ch_positions.add(order)
            n_ch += 1
        self.stdout.write(self.style.SUCCESS(
            f'初始化完成：新增分类 {n_cat} 个，渠道 {n_ch} 个（已有位置则跳过，不覆盖改名）'))
