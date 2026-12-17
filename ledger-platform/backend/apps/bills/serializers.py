"""账单序列化器：创建时校验分类类型与账单类型一致，且分类/渠道属于当前账号或系统内置。"""
from decimal import Decimal

from rest_framework import serializers

from apps.accounts.models import UserProfile
from .models import Bill, Category, Channel


class CategorySerializer(serializers.ModelSerializer):
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    owner_name = serializers.CharField(source='owner.username', read_only=True, default='系统')

    class Meta:
        model = Category
        fields = ['id', 'name', 'type', 'type_display', 'parent', 'owner', 'owner_name',
                  'sort_order', 'is_active', 'created_at']
        read_only_fields = ['id', 'owner', 'created_at']


class ChannelSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source='owner.username', read_only=True, default='系统')

    class Meta:
        model = Channel
        fields = ['id', 'name', 'owner', 'owner_name', 'sort_order', 'is_active', 'created_at']
        read_only_fields = ['id', 'owner', 'created_at']


class BillSerializer(serializers.ModelSerializer):
    # 允许 0 元账单（仅作备注记录），同时与前端一致地拒绝负数
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0'))
    category_name = serializers.CharField(source='category.name', read_only=True)
    parent_name = serializers.CharField(source='category.parent', read_only=True)
    channel_name = serializers.CharField(source='channel.name', read_only=True, default='')
    owner_name = serializers.CharField(source='owner.username', read_only=True)
    amount_display = serializers.CharField(source='__str__', read_only=True)

    class Meta:
        model = Bill
        fields = ['id', 'owner', 'owner_name', 'type', 'amount', 'category', 'category_name',
                  'parent_name', 'channel', 'channel_name', 'bill_date', 'note',
                  'is_archived', 'archived_at', 'created_at', 'updated_at', 'amount_display']
        read_only_fields = ['id', 'owner', 'is_archived', 'archived_at', 'created_at', 'updated_at']

    def validate(self, attrs):
        request = self.context.get('request')
        user = request.user if request else None
        category = attrs.get('category')
        channel = attrs.get('channel')
        bill_type = attrs.get('type') or (self.instance.type if self.instance else None)
        if category and bill_type and category.type != bill_type:
            raise serializers.ValidationError({'category': '分类类型与账单类型不一致'})
        if user:
            for obj, label in ((category, '分类'), (channel, '渠道')):
                if obj and obj.owner_id and obj.owner_id != user.id and not user.is_superuser:
                    raise serializers.ValidationError({label: '不能使用该账号下的私有数据'})
        return attrs
