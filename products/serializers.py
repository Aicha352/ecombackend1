from rest_framework import serializers
from .models import Product
from django.conf import settings

class ProductSerializer(serializers.ModelSerializer):
    is_in_stock = serializers.ReadOnlyField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'description', 'price', 'stock_quantity', 
            'is_in_stock', 'is_active', 'image', 'image_url', 'category', 
            'brand', 'sku', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'sku', 'created_at', 'updated_at']
    
    def get_image_url(self, obj):
        """Retourne l'URL complète de l'image"""
        if obj.image and hasattr(obj.image, 'url'):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None
    
    def validate_price(self, value):
        """Valide que le prix est positif"""
        if value < 0:
            raise serializers.ValidationError("Le prix doit être positif")
        return value
    
    def validate_stock_quantity(self, value):
        """Valide que la quantité en stock est positive"""
        if value < 0:
            raise serializers.ValidationError("La quantité en stock doit être positive")
        return value

class ProductListSerializer(serializers.ModelSerializer):
    """Serializer simplifié pour la liste des produits"""
    is_in_stock = serializers.ReadOnlyField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'price', 'stock_quantity', 'is_in_stock', 'is_active', 'image_url', 'category', 'brand']
    
    def get_image_url(self, obj):
        """Retourne l'URL complète de l'image"""
        if obj.image and hasattr(obj.image, 'url'):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

class ProductStockUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour le stock"""
    
    class Meta:
        model = Product
        fields = ['stock_quantity']
    
    def validate_stock_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError("La quantité en stock doit être positive")
        return value

class ProductImageSerializer(serializers.ModelSerializer):
    """Serializer pour l'upload d'images de produits"""
    
    class Meta:
        model = Product
        fields = ['image']
    
    def validate_image(self, value):
        """Valide le fichier image"""
        if value:
            # Vérifier la taille du fichier (max 5MB)
            if value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError("L'image ne doit pas dépasser 5MB")
            
            # Vérifier le type de fichier
            allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
            if value.content_type not in allowed_types:
                raise serializers.ValidationError("Type de fichier non supporté. Utilisez JPEG, PNG, GIF ou WebP")
        
        return value

