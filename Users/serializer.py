from rest_framework import serializers
from .models import CustomUser, Permission, UserPermission
from activities.serializers import ActivitySerializer

class CustomUserSerializer(serializers.ModelSerializer):
    """Serializer pour les utilisateurs personnalisés"""
    
    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'is_active', 'is_staff', 'role']


class PermissionSerializer(serializers.ModelSerializer):
    """Serializer pour les permissions"""
    
    class Meta:
        model = Permission
        fields = ['id', 'code', 'description']


class UserPermissionSerializer(serializers.ModelSerializer):
    """Serializer pour les permissions utilisateur"""
    permission = PermissionSerializer(read_only=True)
    permission_id = serializers.IntegerField(write_only=True)
    attributed_by = CustomUserSerializer(read_only=True)
    
    class Meta:
        model = UserPermission
        fields = ['id', 'permission', 'permission_id', 'attributed_at', 'attributed_by']
        
class DashboardStatsSerializer(serializers.Serializer):
    """Serializer pour les statistiques du dashboard"""
    counts = serializers.DictField()
    agences_by_level = serializers.DictField()
    stock_movements = serializers.DictField()
    recent_activities = ActivitySerializer(many=True, read_only=True)