"""基于消费记录生成规则化分析与建议；预留大模型接口。"""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Min, Max
from apps.accounts.permissions import PasswordMustBeSet
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stats import services
from apps.stats.views import parse_query, scoped_queryset


class InsightView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        p = request.query_params
        qs = parse_query(scoped_queryset(request), request)
        today = date.today()
        period = p.get('period', 'recent30')

        # ---- 计算分析区间、标签、简述（用于建议文案） ----
        start = end = None
        if period == 'week':
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
            label, pt = f'本周（{start.isoformat()} ~ {end.isoformat()}）', '本周'
        elif period == 'month':
            try:
                year = int(p.get('year', today.year)); month = int(p.get('month', today.month))
            except ValueError:
                year, month = today.year, today.month
            start = date(year, month, 1)
            end = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
            label, pt = f'{year}年{month}月', f'{year}年{month}月'
        elif period == 'year':
            try:
                year = int(p.get('year', today.year))
            except ValueError:
                year = today.year
            start, end = date(year, 1, 1), date(year, 12, 31)
            label, pt = f'{year}年', f'{year}年'
        elif period == 'custom':
            try:
                start = date.fromisoformat(p['date_from']) if p.get('date_from') else None
                end = date.fromisoformat(p['date_to']) if p.get('date_to') else None
            except ValueError:
                start = end = None
            rng = ' ~ '.join(x for x in [p.get('date_from'), p.get('date_to')] if x)
            label, pt = f'自定义（{rng}）' if rng else '自定义区间', '所选区间'
        elif period == 'all':
            label, pt = '全部数据', '全部数据'
        else:  # recent30 默认
            start, end = today - timedelta(days=30), today
            label, pt = '近30天', '近30天'

        # custom / all 未给定完整区间时，用数据实际日期范围补齐
        if start is None or end is None:
            rng = qs.aggregate(mn=Min('bill_date'), mx=Max('bill_date'))
            if start is None:
                start = rng['mn']
            if end is None:
                end = rng['mx']

        # 叠加 period 区间过滤（parse_query 已处理 date_from/date_to 及分类/渠道/类型）
        if start is not None:
            qs = qs.filter(bill_date__gte=start)
        if end is not None:
            qs = qs.filter(bill_date__lte=end)

        # 跨度天数与工作日/周末天数，用于日均建议
        if start is not None and end is not None:
            span_days = max((end - start).days + 1, 1)
            weekday_days = weekend_days = 0
            cur = start
            while cur <= end:
                if cur.weekday() >= 5:
                    weekend_days += 1
                else:
                    weekday_days += 1
                cur += timedelta(days=1)
        else:
            span_days, weekday_days, weekend_days = 1, 1, 0

        o = services.overview(qs)
        expense_cat = services.by_category(qs, 'expense')
        income_cat = services.by_category(qs, 'income')
        tips = []

        if o['expense'] > 0:
            rate = o['balance'] / o['expense']
            if rate < 0:
                tips.append({'level': 'danger', 'title': f'{pt}支出大于收入',
                             'detail': f'净流出 {abs(o["balance"]):.2f} 元，建议先压缩非必要支出。'})
            elif rate < 0.3:
                tips.append({'level': 'warn', 'title': '结余率偏低',
                             'detail': f'结余仅占支出 {rate * 100:.1f}%，建议设定预算上限。'})
            else:
                tips.append({'level': 'ok', 'title': f'{pt}收支健康',
                             'detail': f'结余 {o["balance"]:.2f} 元，保持当前节奏。'})

        if expense_cat:
            top = expense_cat[0]
            total = sum(x['total'] for x in expense_cat) or 1
            share = top['total'] / total
            if share > 0.4:
                tips.append({'level': 'warn', 'title': f'「{top["name"]}」占比偏高',
                             'detail': f'占总支出 {share * 100:.1f}%（{top["total"]:.2f} 元），检查是否有可缩减项。'})

        dining = [x for x in expense_cat if x['parent'] in ('餐饮美食', '餐饮') or x['name'] in
                  ('早餐费用', '午餐费用', '晚餐费用', '外卖费用', '餐饮消费')]
        dining_total = sum(x['total'] for x in dining)
        if dining_total > 0:
            daily = dining_total / span_days
            tips.append({'level': 'info', 'title': '餐饮支出提醒',
                         'detail': f'{pt}餐饮合计 {dining_total:.2f} 元，日均 {daily:.2f} 元。'})

        # 周中与周末消费对比
        weekday_sum = Decimal('0')
        weekend_sum = Decimal('0')
        for bill in qs.filter(type='expense').only('bill_date', 'amount'):
            if bill.bill_date.weekday() >= 5:
                weekend_sum += bill.amount
            else:
                weekday_sum += bill.amount
        if weekday_sum and weekend_sum and weekday_days and weekend_days:
            wd = weekday_sum / weekday_days
            we = weekend_sum / weekend_days
            if we > wd * Decimal('1.5'):
                tips.append({'level': 'warn', 'title': '周末消费明显高于工作日',
                             'detail': f'周末日均 {we:.2f} 元，工作日日均 {wd:.2f} 元，出游购物建议提前设预算。'})

        if income_cat:
            top_income = income_cat[0]
            tips.append({'level': 'info', 'title': f'主要收入来源：{top_income["name"]}',
                         'detail': f'{pt}贡献 {top_income["total"]:.2f} 元。'})

        if not tips:
            tips.append({'level': 'info', 'title': '该区间暂无足够数据',
                         'detail': '试试切换区间或调整筛选条件。'})

        return Response({
            'period': label,
            'period_key': period,
            'range': [start.isoformat(), end.isoformat()] if (start and end) else None,
            'overview': o,
            'expense_by_category': expense_cat[:8],
            'income_by_category': income_cat[:8],
            'tips': tips,
            'ai_enabled': False,
            'ai_hint': '如需大模型建议，可在此接口接入本地 Ollama 或云端 API。',
        })
