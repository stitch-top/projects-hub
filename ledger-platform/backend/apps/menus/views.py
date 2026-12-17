"""菜单接口：当前用户取自己的菜单；管理员做菜单 CRUD 与批量授权。"""
from rest_framework import status, viewsets
from rest_framework.decorators import action
from apps.accounts.permissions import PasswordMustBeSet
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsPlatformAdmin
from .models import Menu, MenuGrant
from .serializers import ManagedMenuSerializer, MenuSerializer, MyMenuSerializer


class MyMenusView(APIView):
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        user = request.user
        qs = Menu.objects.filter(is_active=True).select_related('parent').prefetch_related('grants')
        if not user.is_superuser:
            visible_ids = [m.id for m in qs
                           if m.grants.filter(role=user.role, can_view=True).exists()]
            qs = qs.filter(id__in=visible_ids)
        data = MyMenuSerializer(qs, many=True, context={'request': request}).data
        # 组装树
        nodes = {m['id']: {**m, 'children': []} for m in data}
        roots = []
        for node in list(nodes.values()):
            parent = node.get('parent')
            if parent and parent in nodes:
                nodes[parent]['children'].append(node)
            else:
                roots.append(node)
        for node in nodes.values():
            node['children'].sort(key=lambda x: (x['sort_order'], x['id']))
        return Response({'menus': roots, 'flat': data})


class MenuViewSet(viewsets.ModelViewSet):
    queryset = Menu.objects.all()
    serializer_class = ManagedMenuSerializer
    permission_classes = [IsPlatformAdmin]
    pagination_class = None  # 菜单为全量配置数据，前端按数组使用

    # 管理入口菜单：禁用/删除会把自己锁在门外，永久保护
    PROTECTED_CODES = {'menus'}

    def get_serializer_class(self):
        return MenuSerializer if self.action in ('create', 'update', 'partial_update') else ManagedMenuSerializer

    def perform_update(self, serializer):
        instance = serializer.instance
        if instance.code in self.PROTECTED_CODES:
            new_code = serializer.validated_data.get('code', instance.code)
            if new_code != instance.code:
                raise ValidationError({'code': '「菜单设计」是管理入口，编码不能修改'})
            new_active = serializer.validated_data.get('is_active', instance.is_active)
            if not new_active:
                raise ValidationError({'is_active': '「菜单设计」是管理入口，不能停用，请先恢复启用其他菜单后再操作'})
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        menu = self.get_object()
        if menu.code in self.PROTECTED_CODES:
            return Response({'detail': '「菜单设计」是管理入口，不能删除'}, status=status.HTTP_400_BAD_REQUEST)
        if menu.children.exists():
            return Response({'detail': '请先删除下级菜单'}, status=status.HTTP_400_BAD_REQUEST)
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['get', 'post'], url_path='grants')
    def grants(self, request):
        """角色授权：GET 读取全部授权；POST 批量保存 {role, items:[...]}。

        注意：GET 与 POST 必须共用同一个 url_path。DRF 路由按 url_path 生成单条路由，
        若拆成两个同名 action，后注册的 GET 会覆盖路由映射，导致 POST 报 405。"""
        if request.method == 'GET':
            grants = MenuGrant.objects.select_related('menu').all()
            return Response([{
                'role': g.role, 'menu': g.menu_id, 'menu_id': g.menu_id,
                'can_view': g.can_view, 'can_create': g.can_create,
                'can_edit': g.can_edit, 'can_delete': g.can_delete,
            } for g in grants])

        role = request.data.get('role')
        items = request.data.get('items', [])
        if role not in dict(MenuGrant.ROLE_CHOICES):
            return Response({'detail': '无效角色'}, status=status.HTTP_400_BAD_REQUEST)
        # 平台管理员权限恒定全开：保存时忽略其提交值，强制四项全开。
        is_admin = role == 'admin'
        attempted_uncheck = 0  # 管理员提交中试图取消的权限项数量
        cleared_ops = 0
        for item in items:
            menu_id = item.get('menu') or item.get('menu_id')
            if not Menu.objects.filter(id=menu_id).exists():
                continue
            if is_admin:
                # 只要提交里有任何一项为 false，就视为尝试取消
                if not all(bool(item.get(k)) for k in
                           ('can_view', 'can_create', 'can_edit', 'can_delete')):
                    attempted_uncheck += 1
                can_view = can_create = can_edit = can_delete = True
            else:
                can_view = bool(item.get('can_view'))
                can_create = bool(item.get('can_create'))
                can_edit = bool(item.get('can_edit'))
                can_delete = bool(item.get('can_delete'))
                # 归一化：未勾选「可查看」时，新增/编辑/删除一律失效
                if not can_view and (can_create or can_edit or can_delete):
                    cleared_ops += 1
                    can_create = can_edit = can_delete = False
            MenuGrant.objects.update_or_create(
                role=role, menu_id=menu_id,
                defaults={
                    'can_view': can_view,
                    'can_create': can_create,
                    'can_edit': can_edit,
                    'can_delete': can_delete,
                },
            )
        if is_admin:
            detail = (f'平台管理员默认拥有全部权限，已忽略 {attempted_uncheck} 项取消操作，权限仍全部开启'
                      if attempted_uncheck
                      else '平台管理员权限已确认（默认全部开启，不可取消）')
        elif cleared_ops:
            detail = f'授权已保存；其中 {cleared_ops} 项未勾选「可查看」，对应操作权限已自动关闭'
        else:
            detail = '授权已保存'
        return Response({'detail': detail, 'count': len(items),
                         'admin_locked': is_admin, 'cleared_ops': cleared_ops})
