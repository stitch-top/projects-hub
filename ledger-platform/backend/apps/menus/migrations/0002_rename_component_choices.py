# 菜单「对应页面」选项显示名与左侧菜单统一（仅 choices 元数据，不涉及表结构变更）
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("menus", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="menu",
            name="component",
            field=models.CharField(
                choices=[
                    ("dashboard", "首页概览"),
                    ("bills", "账单管理"),
                    ("categories", "账单分类"),
                    ("stats-query", "查询统计"),
                    ("stats-weekly", "每周汇总"),
                    ("stats-monthly", "每月汇总"),
                    ("stats-yearly", "每年汇总"),
                    ("analysis", "消费分析"),
                    ("accounts", "账号与授权"),
                    ("menus", "菜单设计"),
                    ("placeholder", "占位页面（自定义）"),
                ],
                default="placeholder",
                max_length=40,
                verbose_name="对应页面",
            ),
        ),
    ]
