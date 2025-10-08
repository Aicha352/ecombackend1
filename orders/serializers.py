from rest_framework import serializers
from .models import Order, OrderProduct
from products.serializers import ProductSerializer

class OrderProductSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    subtotal = serializers.ReadOnlyField()
    
    class Meta:
        model = OrderProduct
        fields = ['id', 'product', 'product_id', 'quantity', 'subtotal']

class OrderSerializer(serializers.ModelSerializer):
    order_products = OrderProductSerializer(many=True, read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'user', 'user_email', 'order_date', 'status', 
            'total_amount', 'order_products', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'order_date', 'total_amount', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        # L'utilisateur est automatiquement assigné depuis le contexte de la requête
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

class OrderCreateSerializer(serializers.ModelSerializer):
    products = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        help_text="Liste des produits avec product_id et quantity"
    )
    
    class Meta:
        model = Order
        fields = ['status', 'products']
    
    def create(self, validated_data):
        products_data = validated_data.pop('products')
        order = Order.objects.create(
            user=self.context['request'].user,
            status=validated_data.get('status', 'pending')
        )
        
        for product_data in products_data:
            OrderProduct.objects.create(
                order=order,
                product_id=product_data['product_id'],
                quantity=product_data['quantity']
            )
        
        order.calculate_total()
        return order

