"""带登录会话校验的 JWT 认证。

登录成功后会把会话标识 sid 写入 token；退出、强制下线、单点登录挤下线
都通过失效 LoginSession 实现，不需要额外的 token blacklist 应用。
"""
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import LoginSession


class SessionJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)

        # 令牌版本：管理员强制下线后递增，所有旧 token 立即失效
        tv = validated_token.get('tv')
        sid = validated_token.get('sid')
        if tv is None or not sid:
            raise AuthenticationFailed('登录已过期，请重新登录')
        try:
            tv = int(tv)
        except (TypeError, ValueError):
            raise AuthenticationFailed('无效的登录令牌')
        if tv != user.token_version:
            raise AuthenticationFailed('账号已被强制下线，请重新登录')

        # 会话标识：单次退出或单点登录挤下线后，该会话的所有 token 立即失效
        session = LoginSession.objects.filter(sid=sid, user=user).first()
        if not session or not session.is_online or session.logout_at or session.revoked:
            raise AuthenticationFailed('账号已退出或已在其他设备登录，请重新登录')

        return user
