from rest_framework import serializers
from .models import Cart, CartProducts
from products.serializers import ProductListSerializer

class CartProductsSerializer(serializers.ModelSerializer):
    """Serializer pour les produits du panier"""
    product = ProductListSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = CartProducts
        fields = ['id', 'product', 'product_id', 'quantity', 'subtotal']
        read_only_fields = ['subtotal']
    
    def get_subtotal(self, obj):
        return obj.subtotal

class CartSerializer(serializers.ModelSerializer):
    """Serializer pour les paniers"""
    user_email = serializers.CharField(source='user.email', read_only=True)
    cart_products = CartProductsSerializer(many=True, read_only=True)
    
    class Meta:
        model = Cart
        fields = ['id', 'user', 'user_email', 'total_price', 'cart_products', 'created_at', 'updated_at', 'is_active']
        read_only_fields = ['user', 'total_price', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Crée un panier et calcule le total"""
        cart = Cart.objects.create(**validated_data)
        cart.calculate_total()
        return cart

class CartCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un panier avec des produits"""
    products = serializers.ListField(
        child=serializers.DictField(
            child=serializers.IntegerField(),
            write_only=True
        ),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Cart
        fields = ['id', 'is_active', 'products']
    
    def create(self, validated_data):
        products_data = validated_data.pop('products', [])
        cart = Cart.objects.create(**validated_data)
        
        for item in products_data:
            CartProducts.objects.create(
                cart=cart, 
                product_id=item['product_id'], 
                quantity=item['quantity']
            )
        
        cart.calculate_total()
        return cart

