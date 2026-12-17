from rest_framework import serializers

from .models import Menu, MenuGrant


class MenuSerializer(serializers.ModelSerializer):
    parent_title = serializers.CharField(source='parent.title', read_only=True, default='')

    class Meta:
        model = Menu
        fields = ['id', 'title', 'code', 'path', 'component', 'icon', 'parent', 'parent_title',
                  'sort_order', 'is_active', 'is_external', 'is_action_page', 'remark', 'created_at']
        read_only_fields = ['id', 'created_at']


class MenuGrantSerializer(serializers.ModelSerializer):
    menu_title = serializers.CharField(source='menu.title', read_only=True)

    class Meta:
        model = MenuGrant
        fields = ['id', 'role', 'menu', 'menu_title', 'can_view', 'can_create', 'can_edit', 'can_delete']
        read_only_fields = ['id', 'menu_title']


class ManagedMenuSerializer(serializers.ModelSerializer):
    """管理员配置页用：把一个菜单的所有角色授权一起返回。"""
    grants = MenuGrantSerializer(many=True, read_only=True)

    class Meta:
        model = Menu
        fields = ['id', 'title', 'code', 'path', 'component', 'icon', 'parent', 'sort_order',
                  'is_active', 'is_external', 'is_action_page', 'remark', 'grants']


class MyMenuSerializer(serializers.ModelSerializer):
    perms = serializers.SerializerMethodField()

    class Meta:
        model = Menu
        fields = ['id', 'title', 'code', 'path', 'component', 'icon', 'parent', 'sort_order',
                  'is_external', 'remark', 'perms']

    FULL_PERMS = {'can_view': True, 'can_create': True, 'can_edit': True, 'can_delete': True}
    EMPTY_PERMS = {'can_view': False, 'can_create': False, 'can_edit': False, 'can_delete': False}

    def get_perms(self, menu):
        user = self.context['request'].user
        # 平台管理员（admin 角色，含超管）默认拥有全部权限，恒定全开，
        # 角色授权对其取消无效，避免管理员把自己锁在门外。
        role = 'admin' if user.is_superuser else user.role
        if role == 'admin':
            return dict(self.FULL_PERMS)
        grant = menu.grants.filter(role=role).first()
        if not grant:
            return dict(self.EMPTY_PERMS)
        return {
            'can_view': grant.can_view,
            'can_create': grant.can_create,
            'can_edit': grant.can_edit,
            'can_delete': grant.can_delete,
        }
