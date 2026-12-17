"""统计聚合服务。所有查询基于调用方传入的 qs，隔离逻辑由调用方保证。"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum, Count, Q


def _sum(qs, bill_type):
    value = qs.filter(type=bill_type).aggregate(total=Sum('amount'))['total']
    return Decimal(value) if value else Decimal('0')


def overview(qs):
    income = _sum(qs, 'income')
    expense = _sum(qs, 'expense')
    return {
        'count': qs.count(),
        'income': float(income),
        'expense': float(expense),
        'balance': float(income - expense),
    }


def by_category(qs, bill_type='expense'):
    rows = (qs.filter(type=bill_type)
            .values('category_id', 'category__name', 'category__parent')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total'))
    return [{'id': r['category_id'], 'name': r['category__name'],
             'parent': r['category__parent'], 'total': float(r['total']), 'count': r['count']}
            for r in rows]


def by_day(qs, start, end, bill_type=None):
    """按日期聚合成连续序列，前端折线图直接用。"""
    days = []
    cur = start
    while cur <= end:
        days.append(cur)
        cur += timedelta(days=1)
    queryset = qs.filter(bill_date__gte=start, bill_date__lte=end)
    if bill_type in ('income', 'expense'):
        queryset = queryset.filter(type=bill_type)
    rows = queryset.values('bill_date').annotate(
        income=Sum('amount', filter=Q(type='income')),
        expense=Sum('amount', filter=Q(type='expense')),
    )
    mapping = {r['bill_date']: r for r in rows}
    return [{
        'date': d.isoformat(),
        'income': float(mapping.get(d, {}).get('income') or 0),
        'expense': float(mapping.get(d, {}).get('expense') or 0),
    } for d in days]


def by_month(qs, year):
    rows = (qs.filter(bill_date__year=year)
            .values('bill_date__month')
            .annotate(income=Sum('amount', filter=Q(type='income')),
                      expense=Sum('amount', filter=Q(type='expense')))
            .order_by('bill_date__month'))
    mapping = {r['bill_date__month']: r for r in rows}
    result = []
    for m in range(1, 13):
        r = mapping.get(m, {})
        result.append({'month': m,
                       'income': float(r.get('income') or 0),
                       'expense': float(r.get('expense') or 0)})
    return result


def by_channel(qs):
    rows = (qs.values('channel__name')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total'))
    return [{'name': r['channel__name'] or '未指定', 'total': float(r['total']), 'count': r['count']}
            for r in rows]
