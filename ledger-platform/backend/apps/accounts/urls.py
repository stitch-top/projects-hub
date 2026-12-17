from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (ChangePasswordView, HeartbeatView, MeView, PersonViewSet,
                    ProfileView, RegisterView, SetPasswordView, UserViewSet)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'persons', PersonViewSet, basename='person')

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('me/', MeView.as_view(), name='me'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('set-password/', SetPasswordView.as_view(), name='set-password'),
    path('heartbeat/', HeartbeatView.as_view(), name='heartbeat'),
    path('', include(router.urls)),
]
