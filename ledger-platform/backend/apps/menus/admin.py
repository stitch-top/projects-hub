from django.contrib import admin

from .models import Menu, MenuGrant


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('title', 'code', 'path', 'parent', 'sort_order', 'is_active', 'is_external')
    list_filter = ('is_active', 'is_external', 'component')


@admin.register(MenuGrant)
class MenuGrantAdmin(admin.ModelAdmin):
    list_display = ('role', 'menu', 'can_view', 'can_create', 'can_edit', 'can_delete')
    list_filter = ('role',)
