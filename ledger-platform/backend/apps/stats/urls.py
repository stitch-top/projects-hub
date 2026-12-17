from django.urls import path

from .views import (DashboardView, MonthlyView, QuerySummaryView, StatsExportView,
                    WeeklyView, YearlyView)

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='stats-dashboard'),
    path('weekly/', WeeklyView.as_view(), name='stats-weekly'),
    path('monthly/', MonthlyView.as_view(), name='stats-monthly'),
    path('yearly/', YearlyView.as_view(), name='stats-yearly'),
    path('query/', QuerySummaryView.as_view(), name='stats-query'),
    path('export/', StatsExportView.as_view(), name='stats-export'),
]
