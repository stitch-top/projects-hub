"""统计接口：仪表盘、周/月/年汇总、条件查询汇总。"""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from openpyxl import Workbook
from apps.accounts.permissions import PasswordMustBeSet
from config.excel import BILL_HEADERS, BILL_WIDTHS, bill_rows, excel_response, write_table
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserProfile
from apps.bills.models import Bill
from . import services


def scoped_queryset(request):
    """与账单接口一致的隔离规则。"""
    user = request.user
    if user.is_superuser or user.role == 'admin':
        owner_id = request.query_params.get('owner_id')
        return Bill.objects.filter(owner_id=owner_id) if owner_id else Bill.objects.all()
    return Bill.objects.filter(owner=user)


def parse_query(qs, request):
    p = request.query_params
    if p.get('type') in ('income', 'expense'):
        qs = qs.filter(type=p['type'])
    if p.get('category_id'):
        qs = qs.filter(category_id=p['category_id'])
    if p.get('channel_id'):
        qs = qs.filter(channel_id=p['channel_id'])
    if p.get('date_from'):
        qs = qs.filter(bill_date__gte=p['date_from'])
    if p.get('date_to'):
        qs = qs.filter(bill_date__lte=p['date_to'])
    return qs


class DashboardView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        user = request.user
        is_admin = user.is_superuser or user.role == 'admin'
        my_qs = Bill.objects.filter(owner=user)
        data = {
            'is_admin': is_admin,
            'my': services.overview(my_qs),
            'accounts_count': 0,
            'accounts': [],
        }
        if is_admin:
            accounts = UserProfile.objects.filter(is_active=True)
            data['accounts_count'] = accounts.count()
            for acc in accounts:
                o = services.overview(Bill.objects.filter(owner=acc))
                data['accounts'].append({
                    'id': acc.id, 'username': acc.username,
                    'role': acc.role, **o,
                })
            data['total'] = services.overview(Bill.objects.all())
        return Response(data)


class WeeklyView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        today = date.today()
        p = request.query_params
        qs = parse_query(scoped_queryset(request), request)
        # 优先使用自由指定的起止日期；否则回退到"选一天定位到那一周"；再否则默认本周
        if p.get('date_from') and p.get('date_to'):
            try:
                start = date.fromisoformat(p['date_from'])
                end = date.fromisoformat(p['date_to'])
            except ValueError:
                start = today - timedelta(days=today.weekday())
                end = start + timedelta(days=6)
        else:
            anchor = today
            if p.get('date'):
                try:
                    anchor = date.fromisoformat(p['date'])
                except ValueError:
                    anchor = today
            start = anchor - timedelta(days=anchor.weekday())
            end = start + timedelta(days=6)
            qs = qs.filter(bill_date__gte=start, bill_date__lte=end)
        if start > end:
            start, end = end, start
        return Response({
            'start': start.isoformat(), 'end': end.isoformat(),
            'overview': services.overview(qs),
            'daily': services.by_day(qs, start, end),
            'by_category_expense': services.by_category(qs, 'expense'),
            'by_category_income': services.by_category(qs, 'income'),
            'by_channel': services.by_channel(qs),
        })


class MonthlyView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        today = date.today()
        try:
            year = int(request.query_params.get('year', today.year))
            month = int(request.query_params.get('month', today.month))
        except ValueError:
            year, month = today.year, today.month
        start = date(year, month, 1)
        end = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
        qs = parse_query(scoped_queryset(request), request)
        # 概览/分类/渠道/折线图统一限定在当月区间
        qs = qs.filter(bill_date__gte=start, bill_date__lte=end)
        return Response({
            'year': year, 'month': month,
            'start': start.isoformat(), 'end': end.isoformat(),
            'overview': services.overview(qs),
            'daily': services.by_day(qs, start, end),
            'by_category_expense': services.by_category(qs, 'expense'),
            'by_category_income': services.by_category(qs, 'income'),
            'by_channel': services.by_channel(qs),
        })


class YearlyView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        today = date.today()
        try:
            year = int(request.query_params.get('year', today.year))
        except ValueError:
            year = today.year
        qs = parse_query(scoped_queryset(request), request)
        # 概览/分类/渠道统一限定在当年区间（by_month 内部已按年过滤）
        qs = qs.filter(bill_date__year=year)
        return Response({
            'year': year,
            'overview': services.overview(qs),
            'monthly': services.by_month(qs, year),
            'by_category_expense': services.by_category(qs, 'expense'),
            'by_category_income': services.by_category(qs, 'income'),
            'by_channel': services.by_channel(qs),
        })


class QuerySummaryView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        qs = parse_query(scoped_queryset(request), request)
        return Response({
            'overview': services.overview(qs),
            'by_category_expense': services.by_category(qs, 'expense'),
            'by_category_income': services.by_category(qs, 'income'),
            'by_channel': services.by_channel(qs),
            'top10': [
                {
                    'bill_date': r['bill_date'],
                    'parent_name': r['category__parent'],
                    'category_name': r['category__name'],
                    'channel_name': r['channel__name'] or '',
                    'note': r['note'],
                    'amount': float(r['amount']),
                    'type': r['type'],
                }
                for r in (qs.values('bill_date', 'note', 'amount', 'type',
                                    'category__parent', 'category__name', 'channel__name')
                          .order_by('-amount')[:10])
            ],
        })


class StatsExportView(APIView):
    """统计导出：复用与统计页完全一致的过滤与隔离规则，导出多工作表 xlsx。

    参数 report=query|weekly|monthly|yearly，其余参数与各统计页一致。
    """
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        report = request.query_params.get('report', 'query')
        p = request.query_params
        today = date.today()
        title_map = {'query': '查询统计', 'weekly': '每周汇总',
                     'monthly': '每月汇总', 'yearly': '每年汇总'}
        title = title_map.get(report, '统计')

        # 与前端各页面一致的时间范围计算
        period_note = ''
        if report == 'weekly':
            if p.get('date_from') and p.get('date_to'):
                try:
                    start = date.fromisoformat(p['date_from'])
                    end = date.fromisoformat(p['date_to'])
                except ValueError:
                    start = today - timedelta(days=today.weekday())
                    end = start + timedelta(days=6)
            else:
                anchor = today
                if p.get('date'):
                    try:
                        anchor = date.fromisoformat(p['date'])
                    except ValueError:
                        pass
                start = anchor - timedelta(days=anchor.weekday())
                end = start + timedelta(days=6)
            if start > end:
                start, end = end, start
            period_note = f'{start.isoformat()} 至 {end.isoformat()}'
        elif report == 'monthly':
            try:
                year = int(p.get('year', today.year)); month = int(p.get('month', today.month))
            except ValueError:
                year, month = today.year, today.month
            start = date(year, month, 1)
            end = date(year + 1, 1, 1) - timedelta(days=1) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
            period_note = f'{year}-{month:02d}'
        elif report == 'yearly':
            try:
                year = int(p.get('year', today.year))
            except ValueError:
                year = today.year
            period_note = f'{year} 年'
        else:
            parts = []
            if p.get('date_from'): parts.append(p['date_from'])
            if p.get('date_to'): parts.append(p['date_to'])
            period_note = ' 至 '.join(parts) if parts else '全部'

        qs = parse_query(scoped_queryset(request), request)
        # 周/月视图按后端固定区间过滤，保证导出与页面展示一致
        if report in ('weekly', 'monthly'):
            qs = qs.filter(bill_date__gte=start, bill_date__lte=end)
        elif report == 'yearly':
            qs = qs.filter(bill_date__year=year)

        overview = services.overview(qs)
        exp_cat = services.by_category(qs, 'expense')
        inc_cat = services.by_category(qs, 'income')
        by_channel = services.by_channel(qs)

        wb = Workbook()
        # 概览
        ws = wb.active
        ws.title = '汇总'
        write_table(ws, ['统计项', '数值'], [
            ['统计范围', period_note],
            ['记录数', overview['count']],
            ['收入合计', overview['income']],
            ['支出合计', overview['expense']],
            ['结余', overview['balance']],
        ], widths=[20, 24])
        for r in range(3, 6):
            ws.cell(row=r, column=2).number_format = '0.00'
        # 分类/渠道
        cat_rows = [['支出', x['name'], x['parent'], x['total'], x['count']] for x in exp_cat]
        cat_rows += [['收入', x['name'], x['parent'], x['total'], x['count']] for x in inc_cat]
        write_table(wb.create_sheet('分类统计'), ['类型', '分类', '一级分类', '金额', '笔数'],
                    cat_rows, widths=[10, 20, 16, 14, 10], money_cols=(4,))
        write_table(wb.create_sheet('渠道统计'), ['渠道', '金额', '笔数'],
                    [[x['name'], x['total'], x['count']] for x in by_channel],
                    widths=[20, 14, 10], money_cols=(2,))
        # 明细
        write_table(wb.create_sheet('账单明细'), BILL_HEADERS,
                    bill_rows(qs.order_by('-bill_date', '-id')), BILL_WIDTHS, money_cols=(6,))
        return excel_response(wb, title + '_' + period_note.replace(' 至 ', '_').replace(' ', ''))
