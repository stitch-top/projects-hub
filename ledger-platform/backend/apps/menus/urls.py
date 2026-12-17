from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import MenuViewSet, MyMenusView

router = DefaultRouter()
router.register(r'items', MenuViewSet, basename='menu')

urlpatterns = [
    path('my/', MyMenusView.as_view(), name='my-menus'),
    path('', include(router.urls)),
]
