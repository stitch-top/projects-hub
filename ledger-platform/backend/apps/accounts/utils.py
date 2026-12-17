"""登录策略公共工具：IP、时段、会话超时。"""
import ipaddress
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import LoginSession


def get_client_ip(request):
    """优先取反向代理透传的第一个 IP，否则取直连 IP。"""
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        ip = xff.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    return ip[:64]


def parse_ip_rules(text):
    """解析逗号/分号/换行分隔的 IP 或 CIDR 网段。"""
    rules = []
    for raw in (text or '').replace(';', '\n').replace(',', '\n').splitlines():
        item = raw.strip()
        if not item or item.startswith('#'):
            continue
        try:
            rules.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            raise ValueError(f'无效 IP 或网段：{item}')
    return rules


def check_ip_allowed(ip, whitelist_text, blacklist_text):
    """返回 (是否允许, 拒绝原因)。"""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False, '无法识别登录 IP'
    if any(addr in net for net in parse_ip_rules(blacklist_text)):
        return False, '当前 IP 在黑名单中，禁止登录'
    whitelist = parse_ip_rules(whitelist_text)
    if whitelist and not any(addr in net for net in whitelist):
        return False, '当前 IP 不在白名单中，禁止登录'
    return True, ''


def check_time_allowed(start, end, now=None):
    """支持跨零点时段；start/end 相同或任一为空表示不限制。"""
    if not start or not end or start == end:
        return True, ''
    now = (now or timezone.localtime()).time()
    if start <= end:
        ok = start <= now <= end
    else:
        ok = now >= start or now <= end
    return ok, '当前时间不在允许登录时段内'


def expire_stale_sessions(user=None):
    """超过 N 分钟无心跳的会话自动置为离线。"""
    minutes = getattr(settings, 'ONLINE_TIMEOUT_MINUTES', 10)
    cutoff = timezone.now() - timedelta(minutes=minutes)
    qs = LoginSession.objects.filter(
        is_online=True, logout_at__isnull=True, revoked=False,
        last_seen_at__lt=cutoff,
    )
    if user is not None:
        qs = qs.filter(user=user)
    count = qs.update(is_online=False, logout_at=timezone.now())
    if user is not None and count:
        user.last_logout_at = timezone.now()
        user.save(update_fields=['last_logout_at'])
    return count
