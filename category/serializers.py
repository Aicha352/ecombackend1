from rest_framework import serializers
from .models import Category

class CategorySerializer(serializers.ModelSerializer):
    """Serializer pour les catégories"""
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_name(self, value):
        """Valide que le nom de la catégorie est unique"""
        if Category.objects.filter(name=value).exclude(id=self.instance.id if self.instance else None).exists():
            raise serializers.ValidationError("Une catégorie avec ce nom existe déjà")
        return value

class CategoryListSerializer(serializers.ModelSerializer):
    """Serializer simplifié pour la liste des catégories"""
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'is_active']

