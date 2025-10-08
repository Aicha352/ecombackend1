from django.db import models
from django.contrib.auth import get_user_model
from orders.models import Order
import uuid

User = get_user_model()

class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('credit_card', 'Carte de crédit'),
        ('debit_card', 'Carte de débit'),
        ('paypal', 'PayPal'),
        ('bank_transfer', 'Virement bancaire'),
        ('cash', 'Espèces'),
        ('check', 'Chèque'),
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
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Montant')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, verbose_name='Méthode de paiement')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Statut')
    transaction_id = models.CharField(max_length=255, blank=True, null=True, verbose_name='ID de transaction')
    transaction_token = models.CharField(max_length=500, blank=True, null=True, verbose_name='Token de transaction')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Paiement'
        verbose_name_plural = 'Paiements'
    
    def __str__(self):
        return f"Paiement #{self.id} - {self.order} - {self.amount}FCFA"
    
    def is_successful(self):
        """Vérifie si le paiement a réussi"""
        return self.status == 'completed'
    
    def is_pending(self):
        """Vérifie si le paiement est en attente"""
        return self.status == 'pending'
    
    def is_failed(self):
        """Vérifie si le paiement a échoué"""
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
    transaction_url = models.TextField(blank=True, null=True)  # URL de paiement LigdiCash
    ligdicash_token = models.TextField(blank=True, null=True)  # Token LigdiCash pour vérification
    response_code = models.CharField(max_length=200, blank=True, null=True)
    source = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    items_data = models.JSONField(blank=True, null=True)  # Stocke les articles de la commande
    
    class Meta:
        ordering = ['-date']
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
    
    def __str__(self):
        return f"{self.transaction_id} - {self.status} - {self.amount} FCFA"
    
    def is_successful(self):
        """Vérifie si la transaction a réussi"""
        return self.status == 'completed'
    
    def is_pending(self):
        """Vérifie si la transaction est en attente"""
        return self.status == 'pending'
    
    def is_failed(self):
        """Vérifie si la transaction a échoué"""
        return self.status == 'failed'