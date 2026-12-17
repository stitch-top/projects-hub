from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BillViewSet, CategoryViewSet, ChannelViewSet

router = DefaultRouter()
router.register('categories', CategoryViewSet, basename='category')
router.register('channels', ChannelViewSet, basename='channel')
router.register('bills', BillViewSet, basename='bill')

urlpatterns = [path('', include(router.urls))]
