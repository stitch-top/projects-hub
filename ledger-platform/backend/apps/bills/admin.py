from django.contrib import admin

from .models import Bill, Category, Channel


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'parent', 'owner', 'sort_order', 'is_active')
    list_filter = ('type', 'is_active')


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'is_active')
    list_filter = ('is_active',)


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('bill_date', 'owner', 'type', 'amount', 'category', 'channel')
    list_filter = ('type', 'bill_date')
    search_fields = ('note',)
