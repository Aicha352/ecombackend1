from django.db import models
from django.contrib.auth import get_user_model
from orders.models import Order
import uuid

User = get_user_model()

class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('orange_bf_sans_redir', 'Orange Money Burkina Faso (Sans redirection)'),
        ('moov_bf_sans_redir', 'Moov Money Burkina Faso (Sans redirection)'),
        ('telecel_bf_sans_redir', 'Telecel Money Burkina Faso (Sans redirection)'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('processing', 'En cours de traitement'),
        ('completed', 'Terminé'),
        ('failed', 'Échoué'),
        ('cancelled', 'Annulé'),
        ('refunded', 'Remboursé'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments', null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=255, blank=True, null=True)
    transaction_token = models.CharField(max_length=500, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'
    
    def __str__(self):
        order_info = f"Commande #{self.order.id}" if self.order else "Sans commande"
        return f"Paiement #{self.id} - {order_info} - {self.amount}FCFA"
    
    def is_successful(self):
        return self.status == 'completed'
    
    def is_pending(self):
        return self.status == 'pending'
    
    def is_failed(self):
        return self.status == 'failed'

class Transaction(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('completed', 'Complétée'),
        ('failed', 'Échouée'),
    ]

    transaction_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    operator = models.CharField(max_length=200, default="Ligdicash")
    phone_number = models.CharField(max_length=200)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=200, choices=STATUS_CHOICES, default="pending")
    transaction_url = models.TextField(blank=True, null=True)
    ligdicash_token = models.TextField(blank=True, null=True)
    response_code = models.CharField(max_length=200, blank=True, null=True)
    source = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    items_data = models.JSONField(blank=True, null=True)
    
    class Meta:
        ordering = ['-date']
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
    
    def __str__(self):
        return f"{self.transaction_id} - {self.status} - {self.amount} FCFA"
    
    def is_successful(self):
        return self.status == 'completed'
    
    def is_pending(self):
        return self.status == 'pending'
    
    def is_failed(self):
        return self.status == 'failed'