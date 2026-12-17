"""账单接口：数据按账号隔离，管理员可带 owner_id 查看指定账号。"""
from django.db.models import Count, Q
from django.db.models.functions import ExtractYear
from django.utils import timezone
from openpyxl import Workbook
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.decorators import action

from config.excel import excel_response, write_bills_export
from apps.accounts.permissions import CanEditBills
from .models import Bill, Category, Channel
from .serializers import BillSerializer, CategorySerializer, ChannelSerializer


class OwnerQuerysetMixin:
    """账单数据权限：owner 即记录的创建人（perform_create 强制写入当前账号）。

    - 账单操作员（editor）：只能增删改查自己新增的记录，任何 owner_id 参数一律忽略；
    - 平台管理员（admin / 超管）：默认可查看与操作所有操作员的记录，
      也可带 owner_id 精确筛选某个账号。
    """

    def owner_queryset(self, queryset):
        user = self.request.user
        if user.is_superuser or user.role == 'admin':
            owner_id = self.request.query_params.get('owner_id')
            return queryset.filter(owner_id=owner_id) if owner_id else queryset
        # 非管理员严格锁定为本人，避免通过 owner_id 越权查看他人账单
        return queryset.filter(owner_id=user.id)


class ActiveToggleMixin:
    """分类/渠道启用/禁用：只改 is_active，不删数据，账单与历史统计完整保留。

    平台管理员可管理全部项（含系统内置，owner 为空）；普通账号仅能管理自己创建的项。
    """

    @staticmethod
    def _parse_active(value):
        if isinstance(value, bool):
            return value
        return str(value).lower() in ('1', 'true', 'yes', 'on')

    def _is_admin(self, user):
        return bool(user.is_superuser or user.role == 'admin')

    def _can_manage(self, instance, user):
        return self._is_admin(user) or instance.owner_id == user.id

    def perform_destroy(self, instance):
        # 兼容旧的 DELETE 调用，等价于「禁用」
        if not self._can_manage(instance, self.request.user):
            return
        instance.is_active = False
        instance.save(update_fields=['is_active'])

    @action(detail=True, methods=['post'], url_path='set-active')
    def set_active(self, request, pk=None):
        """单条启用/禁用：POST {active: true|false}"""
        instance = self.get_object()
        if not self._can_manage(instance, request.user):
            return Response({'detail': '无权修改该项'}, status=status.HTTP_403_FORBIDDEN)
        instance.is_active = self._parse_active(request.data.get('active', False))
        instance.save(update_fields=['is_active'])
        return Response({'detail': '已启用' if instance.is_active else '已禁用', 'is_active': instance.is_active})

    @action(detail=False, methods=['post'], url_path='batch-set-active')
    def batch_set_active(self, request):
        """批量启用/禁用：POST {ids: [], active: true|false}"""
        ids = request.data.get('ids', [])
        active = self._parse_active(request.data.get('active', False))
        qs = self.get_queryset().filter(id__in=ids)
        if not self._is_admin(request.user):
            qs = qs.filter(owner_id=request.user.id)
        count = qs.update(is_active=active)
        return Response({'detail': f'已{"启用" if active else "禁用"} {count} 项', 'count': count})

    def perform_update(self, serializer):
        # 普通账号只能编辑自己创建的项；管理员可编辑系统内置项
        if not self._can_manage(serializer.instance, self.request.user):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('无权修改该项')
        serializer.save()

    def _legacy_qs(self, request, ids):
        qs = self.get_queryset().filter(id__in=ids)
        return qs if self._is_admin(request.user) else qs.filter(owner_id=request.user.id)

    # 以下为旧接口别名，保留兼容，前端已不再使用
    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        ids = request.data.get('ids', [])
        count = self._legacy_qs(request, ids).update(is_active=False)
        return Response({'detail': f'已禁用 {count} 项', 'count': count})

    @action(detail=False, methods=['post'], url_path='batch-restore')
    def batch_restore(self, request):
        ids = request.data.get('ids', [])
        count = self._legacy_qs(request, ids).update(is_active=True)
        return Response({'detail': f'已启用 {count} 项', 'count': count})


class CategoryViewSet(ActiveToggleMixin, OwnerQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [CanEditBills]
    pagination_class = None  # 分类为全量配置数据，前端按数组使用

    def get_queryset(self):
        qs = Category.objects.filter(Q(owner__isnull=True) | Q(owner=self.request.user))
        return qs.order_by('sort_order', 'id')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ChannelViewSet(ActiveToggleMixin, OwnerQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = ChannelSerializer
    permission_classes = [CanEditBills]
    pagination_class = None  # 渠道为全量配置数据，前端按数组使用

    def get_queryset(self):
        return Channel.objects.filter(Q(owner__isnull=True) | Q(owner=self.request.user)).order_by('sort_order', 'id')

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class BillViewSet(OwnerQuerysetMixin, viewsets.ModelViewSet):
    serializer_class = BillSerializer
    permission_classes = [CanEditBills]

    @staticmethod
    def _parse_bool(value, default=False):
        if value is None:
            return default
        return str(value).lower() in ('1', 'true', 'yes', 'on')

    def get_queryset(self):
        qs = self.owner_queryset(Bill.objects.select_related('category', 'channel', 'owner'))
        p = self.request.query_params
        # 归档页签：archived=true 只看已归档；默认（false/不传）只看未归档
        qs = qs.filter(is_archived=self._parse_bool(p.get('archived')))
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
        if p.get('year'):
            qs = qs.filter(bill_date__year=p['year'])
        if p.get('keyword'):
            qs = qs.filter(Q(note__icontains=p['keyword']) | Q(category__name__icontains=p['keyword']))
        return qs

    @action(detail=False, methods=['get'], url_path='archive-years')
    def archive_years(self, request):
        """返回归档账单按 bill_date 年份分组的年份列表，供归档页年份下拉使用。"""
        qs = self.owner_queryset(Bill.objects.filter(is_archived=True))
        rows = (qs.annotate(y=ExtractYear('bill_date'))
                  .values('y').annotate(count=Count('id')).order_by('-y'))
        return Response([{'year': r['y'], 'count': r['count']} for r in rows if r['y']])

    def get_object(self):
        # detail 操作（查看/编辑/删除）按 id 定位，不受归档页签过滤影响，
        # 这样归档记录仍可查看，编辑/删除则由 perform_* 给出明确的只读提示。
        qs = self.owner_queryset(Bill.objects.select_related('category', 'channel', 'owner'))
        from rest_framework.generics import get_object_or_404
        obj = get_object_or_404(qs, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, obj)
        return obj

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        # 已归档账单只读：禁止任何编辑
        if serializer.instance.is_archived:
            raise PermissionDenied('已归档账单不可编辑，请先还原')
        serializer.save()

    def perform_destroy(self, instance):
        # 已归档账单只读：禁止单条删除
        if instance.is_archived:
            raise PermissionDenied('已归档账单不可删除，请先还原')
        instance.delete()

    def _batch_qs(self, request, ids, archived):
        """按 id 集合取当前隔离范围、指定归档状态的账单。"""
        return self.owner_queryset(
            Bill.objects.filter(id__in=ids, is_archived=archived)
        )

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        """批量删除未归档账单：POST {ids: []}（真实删除，与单条删除一致）。"""
        ids = request.data.get('ids', [])
        count, _ = self._batch_qs(request, ids, False).delete()
        return Response({'detail': f'已删除 {count} 条记录', 'count': count})

    @action(detail=False, methods=['post'], url_path='batch-archive')
    def batch_archive(self, request):
        """批量归档/还原：POST {ids: [], archived: true|false}。"""
        ids = request.data.get('ids', [])
        to_archive = self._parse_bool(request.data.get('archived', True), True)
        if to_archive:
            count = self._batch_qs(request, ids, False).update(
                is_archived=True, archived_at=timezone.now())
            detail = f'已归档 {count} 条记录'
        else:
            count = self._batch_qs(request, ids, True).update(
                is_archived=False, archived_at=None)
            detail = f'已还原 {count} 条记录'
        return Response({'detail': detail, 'count': count})

    @action(detail=False, methods=['get'], url_path='export')
    def export(self, request):
        """导出勾选的账单 xlsx：ids=1,2,3（逗号分隔），仅在当前账号与页签范围内导出。"""
        p = request.query_params
        archived = self._parse_bool(p.get('archived'))
        ids = [int(x) for x in p.get('ids', '').split(',') if x.strip().isdigit()]
        qs = self.owner_queryset(
            Bill.objects.filter(id__in=ids, is_archived=archived)
        ).order_by('-bill_date', '-id')
        wb = Workbook()
        name = '归档记录' if archived else '账单明细'
        write_bills_export(wb, qs, name)
        return excel_response(wb, name)

    @action(detail=False, methods=['delete'], url_path='clear')
    def clear(self, request):
        """按条件批量删除未归档账单（软约束：管理员可跨账号，普通账号仅本人）。"""
        qs = self.get_queryset()  # 已限定 is_archived=False
        p = request.query_params
        if p.get('date_from'):
            qs = qs.filter(bill_date__gte=p['date_from'])
        if p.get('date_to'):
            qs = qs.filter(bill_date__lte=p['date_to'])
        count, _ = qs.delete()
        return Response({'detail': f'已删除 {count} 条记录'})
