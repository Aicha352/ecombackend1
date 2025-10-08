from rest_framework import serializers
from .models import Payment, Transaction
from orders.serializers import OrderSerializer

class PaymentSerializer(serializers.ModelSerializer):
    """Serializer pour les paiements"""
    order = OrderSerializer(read_only=True)
    order_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'order', 'order_id', 'amount', 'payment_method', 
            'status', 'transaction_id', 'transaction_token', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_amount(self, value):
        """Valide que le montant est positif"""
        if value <= 0:
            raise serializers.ValidationError("Le montant doit être positif")
        return value
    
    def validate(self, data):
        """Valide les données du paiement"""
        if data.get('status') == 'completed' and not data.get('transaction_id'):
            raise serializers.ValidationError("Un ID de transaction est requis pour un paiement terminé")
        return data

class PaymentCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer un paiement"""
    
    class Meta:
        model = Payment
        fields = ['order_id', 'amount', 'payment_method', 'status']
    
    def create(self, validated_data):
        """Crée un paiement"""
        return Payment.objects.create(**validated_data)

class PaymentUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour un paiement"""
    
    class Meta:
        model = Payment
        fields = ['status', 'transaction_id', 'transaction_token']
    
    def update(self, instance, validated_data):
        """Met à jour un paiement"""
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

class TransactionSerializer(serializers.ModelSerializer):
    """Serializer pour les transactions"""
    user_email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'transaction_id', 'user_email', 'amount', 'operator', 'phone_number', 
            'date', 'status', 'transaction_url', 'ligdicash_token', 'response_code', 
            'source', 'description', 'items_data'
        ]
        read_only_fields = ['transaction_id', 'date', 'user_email']
    
    def validate_amount(self, value):
        """Valide que le montant est positif"""
        if value <= 0:
            raise serializers.ValidationError("Le montant doit être positif")
        return value

class TransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer pour créer une transaction"""
    
    class Meta:
        model = Transaction
        fields = ['amount', 'phone_number', 'description']
    
    def create(self, validated_data):
        """Crée une transaction"""
        validated_data['user'] = self.context['request'].user
        return Transaction.objects.create(**validated_data)
