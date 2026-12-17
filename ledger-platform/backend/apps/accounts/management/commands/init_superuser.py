"""初始化超级管理员：python manage.py init_superuser（默认 admin / admin@2026.com）"""
from django.core.management.base import BaseCommand

from apps.accounts.models import UserProfile


class Command(BaseCommand):
    help = '创建或升级平台超级管理员（幂等）'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin', help='管理员账号，默认 admin')
        parser.add_argument('--password', default='admin@2026.com', help='管理员密码，默认 admin@2026.com')
        parser.add_argument('--email', default='', help='管理员邮箱')

    def handle(self, *args, **opts):
        username = opts['username']
        password = opts['password']
        user = UserProfile.objects.filter(username=username).first()
        if user is None:
            if not password:
                import secrets
                password = secrets.token_urlsafe(12)
                self.stdout.write(self.style.WARNING(f'未指定密码，已随机生成：{password}'))
            user = UserProfile(username=username, email=opts['email'], role='admin',
                               is_staff=True, is_superuser=True, is_active=True)
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f'超级管理员已创建：{username}'))
        else:
            user.role = 'admin'
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True
            if password:
                user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f'已将 {username} 升级/确认为超级管理员'))
