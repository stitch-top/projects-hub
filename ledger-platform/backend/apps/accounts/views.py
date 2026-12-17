"""账号接口：登录、退出、心跳、注册、当前用户、账号管理与登录策略。"""
import secrets

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import LoginSession, UserProfile
from .permissions import IsPlatformAdmin, PasswordMustBeSet
from .serializers import (ChangePasswordSerializer, InitialPasswordSerializer,
                          LoginSessionSerializer, PersonSerializer, ProfileSerializer,
                          RegisterSerializer, RoleUpdateSerializer, UserSerializer)
from apps.bills.models import Bill

from .utils import (check_ip_allowed, check_time_allowed, expire_stale_sessions,
                    get_client_ip)


def delete_account_cascade(user):
    """先删账单再删账号，绕开账单分类的 PROTECT 约束，保证关联数据全部清除。"""
    with transaction.atomic():
        Bill.objects.filter(owner=user).delete()
        user.delete()


def batch_delete_accounts(ids):
    """按 id 批量删除账号（含级联账单），自动跳过超级管理员，返回 (删除数, 跳过数)。"""
    users = list(UserProfile.objects.filter(id__in=ids))
    deleted = skipped = 0
    for user in users:
        if user.is_superuser:
            skipped += 1
            continue
        delete_account_cascade(user)
        deleted += 1
    return deleted, skipped


PERSON_FIELDS = [
    'real_name', 'gender', 'birth_date', 'ethnicity', 'native_place',
    'school', 'major', 'education_level', 'remark',
]


def create_account_with_activation(username, email='', phone='', role='editor'):
    """创建账号并生成一次性激活码，管理员与人员管理共用。"""
    code = secrets.token_urlsafe(9)
    user = UserProfile(
        username=username,
        email=email,
        phone=phone,
        role=role,
        must_set_password=True,
        activation_code=code,
    )
    user.set_unusable_password()
    user.save()
    return user, code


class LoginView(APIView):
    """登录并返回 JWT；登录成功后按账号策略进行限制并创建会话。"""
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        user = UserProfile.objects.filter(username=username).first()
        if not user:
            return Response({'detail': '账号或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            return Response({'detail': '账号已被停用'}, status=status.HTTP_403_FORBIDDEN)

        # 首次登录：必须用激活码，且只能用一次
        if user.must_set_password:
            if not user.activation_code or password != user.activation_code:
                return Response({'detail': '账号或激活码错误'}, status=status.HTTP_401_UNAUTHORIZED)
        # 正常登录：校验密码哈希（管理员建号时为不可用密码，无法通过）
        elif not user.check_password(password):
            return Response({'detail': '账号或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)

        ip = get_client_ip(request)
        now = timezone.now()

        # 先清理超时会话，再执行策略校验
        expire_stale_sessions(user)
        allowed, reason = check_ip_allowed(ip, user.ip_whitelist, user.ip_blacklist)
        if not allowed:
            return Response({'detail': reason}, status=status.HTTP_403_FORBIDDEN)
        allowed, reason = check_time_allowed(user.allowed_login_start, user.allowed_login_end, now)
        if not allowed:
            return Response({'detail': reason}, status=status.HTTP_403_FORBIDDEN)
        if user.max_login_count and user.login_count >= user.max_login_count:
            return Response({'detail': '累计登录次数已达上限，请联系管理员'}, status=status.HTTP_403_FORBIDDEN)

        active_sessions = LoginSession.objects.filter(
            user=user, is_online=True, logout_at__isnull=True, revoked=False,
        )
        if user.single_session:
            # 单点登录：新登录把旧会话全部挤下线
            active_sessions.update(is_online=False, logout_at=now, revoked=True)
        elif user.max_concurrent_sessions and active_sessions.count() >= user.max_concurrent_sessions:
            return Response({'detail': '在线会话数已达上限，请先退出其他设备'}, status=status.HTTP_403_FORBIDDEN)

        session = LoginSession.objects.create(
            user=user,
            sid=secrets.token_urlsafe(24),
            ip=ip,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:255],
        )

        refresh = RefreshToken.for_user(user)
        # 自定义声明：会话标识 + 令牌版本，退出/强制下线后立即失效
        refresh['sid'] = session.sid
        refresh['tv'] = user.token_version

        user.login_count += 1
        user.last_login_at = now
        user.last_login_ip = ip
        user.last_seen_at = now
        user.save(update_fields=['login_count', 'last_login_at', 'last_login_ip', 'last_seen_at'])

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
            'must_set_password': user.must_set_password,
        })


class LogoutView(APIView):
    """退出当前会话：失效该会话的 access/refresh token。"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        sid = request.auth.get('sid') if hasattr(request.auth, 'get') else None
        now = timezone.now()
        if sid:
            LoginSession.objects.filter(sid=sid, user=request.user).update(
                is_online=False, logout_at=now, revoked=True,
            )
        request.user.last_logout_at = now
        request.user.save(update_fields=['last_logout_at'])
        return Response({'detail': '已退出登录'})


class HeartbeatView(APIView):
    """前端定时上报活跃状态，用于在线判定与会话超时。"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        now = timezone.now()
        sid = request.auth.get('sid') if hasattr(request.auth, 'get') else None
        if sid:
            LoginSession.objects.filter(sid=sid, user=request.user, is_online=True).update(last_seen_at=now)
        request.user.last_seen_at = now
        request.user.save(update_fields=['last_seen_at'])
        return Response({'detail': 'ok'})


class SetPasswordView(APIView):
    """首次登录设置自己的密码，任何人不得代设。"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.must_set_password:
            return Response({'detail': '该账号已设置密码，无需重复操作'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = InitialPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['password'])
        user.must_set_password = False
        user.activation_code = ''
        user.save(update_fields=['password', 'must_set_password', 'activation_code'])
        return Response({'detail': '密码设置成功，激活码已失效'})


class RegisterView(APIView):
    """公开注册，新账号默认为只读角色。"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MeView(APIView):
    """当前用户信息，未设密码的账号也能读取（用于前端跳转判断）。"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


def profile_payload(user):
    options = [{'value': code, 'label': label,
                'url': f'/static/avatars/{code}.svg'}
               for code, label in UserProfile.SYSTEM_AVATARS]
    return {**ProfileSerializer(user).data, 'system_avatar_options': options}


class ProfileView(APIView):
    """当前账号自己查看/维护个人资料与头像。"""
    permission_classes = [PasswordMustBeSet]

    def get(self, request):
        return Response(profile_payload(request.user))

    def put(self, request):
        return self.update(request)

    def patch(self, request):
        return self.update(request)

    def update(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(profile_payload(request.user))


class ChangePasswordView(APIView):
    """当前账号修改密码；成功后失效全部会话，强制重新登录。"""
    permission_classes = [PasswordMustBeSet]

    def post(self, request):
        user = request.user
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'old_password': '原密码不正确'}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        with transaction.atomic():
            user.set_password(serializer.validated_data['password'])
            user.token_version += 1
            user.last_logout_at = now
            user.save(update_fields=['password', 'token_version', 'last_logout_at'])
            user.login_sessions.filter(logout_at__isnull=True).update(
                is_online=False, logout_at=now, revoked=True,
            )
        return Response({'detail': '密码修改成功，请使用新密码重新登录'})


class PersonViewSet(viewsets.ModelViewSet):
    """人员管理：维护账号对应的人员档案，仅管理员可用。"""
    queryset = UserProfile.objects.all().order_by('id')
    serializer_class = PersonSerializer
    permission_classes = [IsPlatformAdmin]
    pagination_class = None

    def get_queryset(self):
        qs = super().get_queryset()
        keyword = self.request.query_params.get('search')
        if keyword:
            qs = qs.filter(
                username__icontains=keyword
            ) | qs.filter(
                real_name__icontains=keyword
            ) | qs.filter(
                email__icontains=keyword
            ) | qs.filter(
                phone__icontains=keyword
            ) | qs.filter(
                native_place__icontains=keyword
            ) | qs.filter(
                school__icontains=keyword
            )
        return qs

    def create(self, request, *args, **kwargs):
        """人员管理新增：同时创建账号、生成激活码并写入人员档案。"""
        username = request.data.get('username', '').strip()
        if not username:
            return Response({'detail': '账号必填'}, status=status.HTTP_400_BAD_REQUEST)
        if UserProfile.objects.filter(username=username).exists():
            return Response({'detail': '账号已存在'}, status=status.HTTP_400_BAD_REQUEST)
        role = request.data.get('role', 'editor')
        if role not in dict(UserProfile.ROLE_CHOICES):
            return Response({'detail': '无效角色'}, status=status.HTTP_400_BAD_REQUEST)

        user, code = create_account_with_activation(
            username,
            email=request.data.get('email', ''),
            phone=request.data.get('phone', ''),
            role=role,
        )
        payload = {field: request.data.get(field) for field in PERSON_FIELDS if field in request.data}
        serializer = PersonSerializer(user, data=payload, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        data = PersonSerializer(user).data
        data['activation_code'] = code
        return Response(data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        """档案编辑允许改角色；超级管理员的角色不可改动。"""
        user = serializer.instance
        role = serializer.validated_data.get('role')
        if role and role not in dict(UserProfile.ROLE_CHOICES):
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'role': '无效角色'})
        if user.is_superuser and role and role != user.role:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'role': '不能修改超级管理员的角色'})
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        """人员与账号是同一条记录，删除时账单等关联数据由数据库级联删除。"""
        user = self.get_object()
        if user.is_superuser:
            return Response({'detail': '不能删除超级管理员'}, status=status.HTTP_400_BAD_REQUEST)
        delete_account_cascade(user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        """批量删除人员（同时删除对应账号及账单），超级管理员自动跳过。"""
        ids = request.data.get('ids') or []
        if not isinstance(ids, list) or not ids:
            return Response({'detail': '请先选择要删除的人员'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, skipped = batch_delete_accounts(ids)
        msg = f'已删除 {deleted} 人'
        if skipped:
            msg += f'，跳过 {skipped} 个超级管理员'
        return Response({'detail': msg, 'deleted': deleted, 'skipped': skipped})


class UserViewSet(viewsets.ModelViewSet):
    """平台账号管理：仅管理员可用。"""
    queryset = UserProfile.objects.all().order_by('-date_joined')
    serializer_class = UserSerializer
    permission_classes = [IsPlatformAdmin]

    def get_serializer_class(self):
        if self.action == 'set_role':
            return RoleUpdateSerializer
        if self.action == 'sessions':
            return LoginSessionSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        qs = super().get_queryset()
        keyword = self.request.query_params.get('search')
        if keyword:
            return qs.filter(username__icontains=keyword) | qs.filter(real_name__icontains=keyword)
        return qs

    def list(self, request, *args, **kwargs):
        expire_stale_sessions()
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        """管理员建号：密码对管理员不可见，生成一次性激活码交给本人首次登录设密码。"""
        username = request.data.get('username', '').strip()
        if not username:
            return Response({'detail': '账号必填'}, status=status.HTTP_400_BAD_REQUEST)
        if UserProfile.objects.filter(username=username).exists():
            return Response({'detail': '账号已存在'}, status=status.HTTP_400_BAD_REQUEST)
        role = request.data.get('role', 'editor')
        if role not in dict(UserProfile.ROLE_CHOICES):
            return Response({'detail': '无效角色'}, status=status.HTTP_400_BAD_REQUEST)
        user, code = create_account_with_activation(
            username,
            email=request.data.get('email', ''),
            phone=request.data.get('phone', ''),
            role=role,
        )
        data = UserSerializer(user).data
        data['activation_code'] = code
        return Response(data, status=status.HTTP_201_CREATED)

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.is_superuser:
            return Response({'detail': '不能删除超级管理员'}, status=status.HTTP_400_BAD_REQUEST)
        delete_account_cascade(user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['post'], url_path='batch-delete')
    def batch_delete(self, request):
        """批量删除账号（含账单等关联数据），超级管理员自动跳过。"""
        ids = request.data.get('ids') or []
        if not isinstance(ids, list) or not ids:
            return Response({'detail': '请先选择要删除的账号'}, status=status.HTTP_400_BAD_REQUEST)
        deleted, skipped = batch_delete_accounts(ids)
        msg = f'已删除 {deleted} 个账号'
        if skipped:
            msg += f'，跳过 {skipped} 个超级管理员'
        return Response({'detail': msg, 'deleted': deleted, 'skipped': skipped})

    @action(detail=True, methods=['post'], url_path='role')
    def set_role(self, request, pk=None):
        """授权：修改角色、启用状态与登录策略。"""
        user = self.get_object()
        if user.is_superuser:
            return Response({'detail': '不能修改超级管理员的权限'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = ['role', 'is_active', 'max_login_count', 'max_concurrent_sessions',
                  'single_session', 'allowed_login_start', 'allowed_login_end',
                  'ip_whitelist', 'ip_blacklist']
        updated = []
        for field in fields:
            if field in serializer.validated_data:
                setattr(user, field, serializer.validated_data[field])
                updated.append(field)
        if updated:
            user.save(update_fields=updated)
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=['get'], url_path='sessions')
    def sessions(self, request, pk=None):
        """查看指定账号的登录会话记录。"""
        user = self.get_object()
        expire_stale_sessions(user)
        queryset = user.login_sessions.all()
        page = self.paginate_queryset(queryset)
        serializer = LoginSessionSerializer(page or queryset, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='force-offline')
    def force_offline(self, request, pk=None):
        """强制下线：失效全部会话并递增令牌版本。"""
        user = self.get_object()
        if user.is_superuser:
            return Response({'detail': '不能强制下线超级管理员'}, status=status.HTTP_400_BAD_REQUEST)
        now = timezone.now()
        user.login_sessions.filter(is_online=True, logout_at__isnull=True).update(
            is_online=False, logout_at=now, revoked=True,
        )
        user.token_version += 1
        user.last_logout_at = now
        user.save(update_fields=['token_version', 'last_logout_at'])
        return Response({'detail': f'已强制下线「{user.username}」的全部会话'})

    @action(detail=True, methods=['post'], url_path='reset-login-count')
    def reset_login_count(self, request, pk=None):
        """清零累计登录次数，便于达到上限后重新开放。"""
        user = self.get_object()
        user.login_count = 0
        user.save(update_fields=['login_count'])
        return Response({'detail': f'已清零「{user.username}」的登录次数'})

    @action(detail=True, methods=['post'], url_path='resend-activation')
    def resend_activation(self, request, pk=None):
        """仅对尚未设密码的账号重发激活码；已设密码账号无法通过此途径改密。"""
        user = self.get_object()
        if not user.must_set_password:
            return Response({'detail': '该账号已设置密码，不能重发激活码；如需变更密码请本人登录后在个人中心操作'},
                            status=status.HTTP_400_BAD_REQUEST)
        code = secrets.token_urlsafe(9)
        user.activation_code = code
        user.save(update_fields=['activation_code'])
        return Response({'detail': '激活码已重新生成', 'activation_code': code})

    @action(detail=False, methods=['get'], url_path='roles')
    def roles(self, request):
        return Response([{'value': v, 'label': l} for v, l in UserProfile.ROLE_CHOICES])
