"""账号相关序列化器。"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .models import LoginSession, UserProfile
from .utils import parse_ip_rules


def avatar_display_url(user):
    """按当前头像方式返回前端可直接显示的相对地址。"""
    if user.avatar_type == 'upload' and user.avatar:
        return user.avatar.url
    if user.avatar_type == 'link' and user.avatar_link:
        return user.avatar_link
    return f'/static/avatars/{user.system_avatar or "avatar-1"}.svg'


class UserSerializer(serializers.ModelSerializer):
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    avatar_display = serializers.SerializerMethodField()
    is_online = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'username', 'email', 'phone', 'real_name', 'gender',
            'birth_date', 'ethnicity', 'native_place', 'school', 'major',
            'education_level', 'role', 'role_display',
            'avatar_type', 'system_avatar', 'avatar', 'avatar_link', 'avatar_display',
            'is_active', 'is_staff', 'is_superuser', 'must_set_password',
            'activation_code', 'date_joined', 'created_at',
            # 登录行为
            'login_count', 'last_login_at', 'last_login_ip', 'last_logout_at',
            'last_seen_at', 'is_online',
            # 登录策略
            'max_login_count', 'max_concurrent_sessions', 'single_session',
            'allowed_login_start', 'allowed_login_end',
            'ip_whitelist', 'ip_blacklist',
        ]
        read_only_fields = [
            'id', 'date_joined', 'created_at', 'is_superuser',
            'real_name', 'gender', 'birth_date', 'ethnicity', 'native_place',
            'school', 'major', 'education_level',
            'avatar_type', 'system_avatar', 'avatar', 'avatar_link', 'avatar_display',
            'login_count', 'last_login_at', 'last_login_ip', 'last_logout_at',
            'last_seen_at', 'is_online', 'max_login_count',
            'max_concurrent_sessions', 'single_session', 'allowed_login_start',
            'allowed_login_end', 'ip_whitelist', 'ip_blacklist',
        ]

    def get_avatar_display(self, obj):
        return avatar_display_url(obj)

    def get_is_online(self, obj):
        minutes = getattr(settings, 'ONLINE_TIMEOUT_MINUTES', 10)
        cutoff = timezone.now() - timedelta(minutes=minutes)
        return obj.login_sessions.filter(
            is_online=True, logout_at__isnull=True, revoked=False,
            last_seen_at__gte=cutoff,
        ).exists()


class ProfileSerializer(serializers.ModelSerializer):
    """当前账号自己维护的资料与头像，不允许改账号、角色和登录策略。"""
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    education_display = serializers.CharField(source='get_education_level_display', read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    avatar_display = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'username', 'role', 'role_display', 'date_joined',
            'email', 'phone', 'real_name', 'gender', 'gender_display',
            'birth_date', 'ethnicity', 'native_place', 'school', 'major',
            'education_level', 'education_display', 'remark',
            'avatar_type', 'system_avatar', 'avatar', 'avatar_link', 'avatar_display',
        ]
        read_only_fields = [
            'id', 'username', 'role', 'role_display', 'date_joined',
            'gender_display', 'education_display', 'avatar_display',
        ]
        extra_kwargs = {
            'email': {'required': False},
            'phone': {'required': False},
        }

    def get_avatar_display(self, obj):
        return avatar_display_url(obj)

    def validate_system_avatar(self, value):
        allowed = {code for code, _ in UserProfile.SYSTEM_AVATARS}
        if value and value not in allowed:
            raise serializers.ValidationError('无效的系统头像')
        return value

    def validate(self, attrs):
        instance = self.instance
        avatar_type = attrs.get('avatar_type', instance.avatar_type if instance else 'system')
        if avatar_type == 'system':
            if not attrs.get('system_avatar', instance.system_avatar if instance else ''):
                raise serializers.ValidationError({'system_avatar': '请选择系统头像'})
        elif avatar_type == 'upload':
            uploaded = attrs.get('avatar')
            if not uploaded and not (instance and instance.avatar):
                raise serializers.ValidationError({'avatar': '请先上传头像'})
        elif avatar_type == 'link':
            link = attrs.get('avatar_link', instance.avatar_link if instance else '')
            if not link:
                raise serializers.ValidationError({'avatar_link': '请填写头像链接'})
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True)
    password = serializers.CharField(required=True, write_only=True,
                                     validators=[validate_password])
    password2 = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password2'):
            raise serializers.ValidationError({'password2': '两次输入的密码不一致'})
        return attrs


class PersonSerializer(serializers.ModelSerializer):
    """人员档案：人员管理页维护，账号本身不可在此修改。"""
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    education_display = serializers.CharField(source='get_education_level_display', read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            'id', 'username', 'real_name', 'gender', 'gender_display',
            'birth_date', 'ethnicity', 'native_place', 'school', 'major',
            'education_level', 'education_display', 'phone', 'email',
            'remark', 'role', 'role_display', 'is_active', 'is_superuser', 'date_joined',
        ]
        read_only_fields = [
            'id', 'username', 'role_display', 'gender_display',
            'education_display', 'is_active', 'is_superuser', 'date_joined',
        ]


class LoginSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginSession
        fields = ['id', 'ip', 'user_agent', 'login_at', 'last_seen_at',
                  'logout_at', 'is_online', 'revoked']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = UserProfile
        fields = ['username', 'email', 'phone', 'password', 'password2']

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password2'):
            raise serializers.ValidationError({'password2': '两次输入的密码不一致'})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = UserProfile(**validated_data)
        user.role = 'editor'
        user.set_password(password)
        user.save()
        return user


class RoleUpdateSerializer(serializers.Serializer):
    """账号授权：角色、启用状态与登录策略。"""
    role = serializers.ChoiceField(choices=UserProfile.ROLE_CHOICES)
    is_active = serializers.BooleanField(required=False)
    max_login_count = serializers.IntegerField(min_value=0, required=False)
    max_concurrent_sessions = serializers.IntegerField(min_value=0, required=False)
    single_session = serializers.BooleanField(required=False)
    allowed_login_start = serializers.TimeField(required=False, allow_null=True)
    allowed_login_end = serializers.TimeField(required=False, allow_null=True)
    ip_whitelist = serializers.CharField(required=False, allow_blank=True)
    ip_blacklist = serializers.CharField(required=False, allow_blank=True)

    def validate_ip_whitelist(self, value):
        try:
            parse_ip_rules(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))
        return value

    def validate_ip_blacklist(self, value):
        try:
            parse_ip_rules(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))
        return value

    def validate(self, attrs):
        for key in ('allowed_login_start', 'allowed_login_end'):
            if attrs.get(key) == '':
                attrs[key] = None
        start = attrs.get('allowed_login_start')
        end = attrs.get('allowed_login_end')
        if bool(start) != bool(end):
            raise serializers.ValidationError({'allowed_login_end': '开始时间和结束时间必须同时设置'})
        return attrs


class InitialPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(required=True, validators=[validate_password])
    password2 = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password2'):
            raise serializers.ValidationError({'password2': '两次输入的密码不一致'})
        return attrs


class SessionTokenRefreshSerializer(TokenRefreshSerializer):
    """刷新 token 时同样校验会话与令牌版本，避免强制下线后被刷新绕过。"""

    def validate(self, attrs):
        data = super().validate(attrs)
        refresh = RefreshToken(attrs['refresh'])
        user = UserProfile.objects.filter(id=refresh.get('user_id')).first()
        tv = refresh.get('tv')
        sid = refresh.get('sid')
        if user is None:
            raise serializers.ValidationError({'detail': '账号不存在'})
        if tv is None or not sid:
            raise serializers.ValidationError({'detail': '登录已过期，请重新登录'})
        if int(tv) != user.token_version:
            raise serializers.ValidationError({'detail': '账号已被强制下线，请重新登录'})
        session = LoginSession.objects.filter(sid=sid, user=user).first()
        if not session or not session.is_online or session.logout_at or session.revoked:
            raise serializers.ValidationError({'detail': '会话已失效，请重新登录'})
        session.last_seen_at = timezone.now()
        session.save(update_fields=['last_seen_at'])
        return data
