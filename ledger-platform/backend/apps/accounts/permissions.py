"""权限判定：基于角色的访问控制。"""
from rest_framework.permissions import BasePermission


class PasswordMustBeSet(BasePermission):
    """尚未设置初始密码的账号，除登录/设密码外一律拒绝访问。"""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and not user.must_set_password)


class IsPlatformAdmin(PasswordMustBeSet):
    """平台管理员或超级用户。"""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        return bool(user.is_superuser or user.role == 'admin')


class CanEditBills(PasswordMustBeSet):
    """管理员与账单操作员可增删改查账单；其余角色一律拒绝。"""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        user = request.user
        return bool(user.is_superuser or user.role in ('admin', 'editor'))
