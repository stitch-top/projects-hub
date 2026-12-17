"""Excel 导出公共工具（openpyxl）。"""
from io import BytesIO
from urllib.parse import quote

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill('solid', fgColor='D9E2F3')


def write_table(ws, headers, rows, widths=None, money_cols=()):
    """向工作表写入一张带表头样式的表格。"""
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal='center', vertical='center')
    for row in rows:
        ws.append(list(row))
    for col in money_cols:
        for cell in ws[chr(64 + col)][1:] if col <= 26 else []:
            cell.number_format = '0.00'
    for i in range(1, len(headers) + 1):
        width = widths[i - 1] if widths and i - 1 < len(widths) else max(12, len(str(headers[i - 1])) * 2 + 2)
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = 'A2'


def excel_response(wb: Workbook, filename: str):
    """把工作簿打包成 xlsx 下载响应，中文文件名做 URL 编码。"""
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    resp['Content-Disposition'] = "attachment; filename*=UTF-8''" + quote(filename + '.xlsx')
    return resp


def bill_rows(qs):
    """账单 queryset → Excel 行（日期/类型/一级分类/分类/渠道/金额/备注/归属）。"""
    rows = []
    for b in qs.select_related('category', 'channel', 'owner'):
        rows.append([
            b.bill_date.isoformat(),
            '收入' if b.type == 'income' else '支出',
            b.category.parent or '',
            b.category.name,
            b.channel.name if b.channel_id else '',
            float(b.amount),
            b.note or '',
            b.owner.username if b.owner_id else '',
        ])
    return rows


BILL_HEADERS = ['日期', '类型', '一级分类', '分类', '渠道', '金额', '备注', '归属账号']
BILL_WIDTHS = [13, 8, 14, 16, 14, 12, 30, 14]

SUMMARY_HEADERS = ['月份', '记录数', '收入合计', '支出合计', '净额(收入-支出)']
SUMMARY_WIDTHS = [14, 10, 14, 14, 18]


def split_by_month(rows):
    """按日期(索引0)的 YYYY-MM 分组，返回 {月份: [行,...]}，最新月在前。"""
    groups = {}
    for r in rows:
        month = str(r[0])[:7]
        groups.setdefault(month, []).append(r)
    return dict(sorted(groups.items(), reverse=True))


def month_totals(rows):
    """计算一组账单行的收入/支出合计（类型索引1，金额索引5）。"""
    income = round(sum(r[5] for r in rows if r[1] == '收入'), 2)
    expense = round(sum(r[5] for r in rows if r[1] == '支出'), 2)
    return income, expense


def _style_bold(ws, row_idx):
    for cell in ws[row_idx]:
        cell.font = Font(bold=True)


def write_month_totals(ws, rows):
    """在月度 sheet 末尾追加合计行（收入/支出/净额）。"""
    income, expense = month_totals(rows)
    ws.append([])
    ncol = len(BILL_HEADERS)
    for label, value in (
        (f'本月收入合计（{sum(1 for r in rows if r[1] == "收入")} 笔）', income),
        (f'本月支出合计（{sum(1 for r in rows if r[1] == "支出")} 笔）', expense),
        ('本月净额（收入-支出）', round(income - expense, 2)),
    ):
        cells = [''] * ncol
        cells[0] = label
        cells[5] = value
        ws.append(cells)
        r = ws.max_row
        _style_bold(ws, r)
        ws.cell(row=r, column=6).number_format = '0.00'


def write_bills_export(wb, qs, base_name):
    """按月分 sheet 导出账单；单月一个明细 sheet，跨月加汇总 sheet + 每月 sheet。"""
    groups = split_by_month(bill_rows(qs))
    if not groups:
        ws = wb.active
        ws.title = base_name
        write_table(ws, BILL_HEADERS, [], BILL_WIDTHS, money_cols=(6,))
        return
    if len(groups) == 1:
        rows = next(iter(groups.values()))
        ws = wb.active
        ws.title = base_name
        write_table(ws, BILL_HEADERS, rows, BILL_WIDTHS, money_cols=(6,))
        write_month_totals(ws, rows)
        return
    # 跨月：汇总 sheet 置顶
    summary = wb.active
    summary.title = '月度汇总'
    write_table(summary, SUMMARY_HEADERS, [], SUMMARY_WIDTHS, money_cols=(3, 4, 5))
    t_income = t_expense = t_count = 0
    for month in groups:
        rows = groups[month]
        income, expense = month_totals(rows)
        summary.append([month, len(rows), income, expense, round(income - expense, 2)])
        t_income += income
        t_expense += expense
        t_count += len(rows)
    summary.append(['总计', t_count, round(t_income, 2), round(t_expense, 2), round(t_income - t_expense, 2)])
    _style_bold(summary, summary.max_row)
    for col in (3, 4, 5):
        for (cell,) in summary.iter_rows(min_row=2, min_col=col, max_col=col):
            cell.number_format = '0.00'
    # 每月明细 sheet
    for month in groups:
        ws = wb.create_sheet(month)
        rows = groups[month]
        write_table(ws, BILL_HEADERS, rows, BILL_WIDTHS, money_cols=(6,))
        write_month_totals(ws, rows)
