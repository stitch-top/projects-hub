"""项目总路由。"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.views import LoginView, LogoutView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/login/', LoginView.as_view(), name='login'),
    path('api/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('api/accounts/', include('apps.accounts.urls')),
    path('api/bills/', include('apps.bills.urls')),
    path('api/stats/', include('apps.stats.urls')),
    path('api/analysis/', include('apps.analysis.urls')),
    path('api/menus/', include('apps.menus.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
