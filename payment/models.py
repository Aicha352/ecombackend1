from django.db import models
from django.contrib.auth import get_user_model
from orders.models import Order
import uuid

User = get_user_model()

class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        # Burkina Faso - Sans redirection (préféré)
        ('orange_bf_sans_redir', 'Orange Money Burkina Faso (Sans redirection)'),
        ('moov_bf_sans_redir', 'Moov Money Burkina Faso (Sans redirection)'),
        ('telecel_bf_sans_redir', 'Telecel Money Burkina Faso (Sans redirection)'),
        ('orange_bf_avec_redir', 'Orange Money Burkina Faso (Avec redirection)'),
        ('moov_bf_avec_redir', 'Moov Money Burkina Faso (Avec redirection)'),
        ('telecel_bf_avec_redir', 'Telecel Money Burkina Faso (Avec redirection)'),
        
        # Côte d'Ivoire
        ('orange_ci_sans_redir', 'Orange Money Côte d\'Ivoire (Sans redirection)'),
        ('mtn_ci_sans_redir', 'MTN Mobile Money Côte d\'Ivoire (Sans redirection)'),
        ('moov_ci_sans_redir', 'Moov Money Côte d\'Ivoire (Sans redirection)'),
        ('orange_ci_avec_redir', 'Orange Money Côte d\'Ivoire (Avec redirection)'),
        ('mtn_ci_avec_redir', 'MTN Mobile Money Côte d\'Ivoire (Avec redirection)'),
        ('moov_ci_avec_redir', 'Moov Money Côte d\'Ivoire (Avec redirection)'),
        
        # Mali
        ('orange_ml_sans_redir', 'Orange Money Mali (Sans redirection)'),
        ('malitel_sans_redir', 'Malitel Money Mali (Sans redirection)'),
        ('orange_ml_avec_redir', 'Orange Money Mali (Avec redirection)'),
        ('malitel_avec_redir', 'Malitel Money Mali (Avec redirection)'),
        
        # Niger
        ('orange_ne_sans_redir', 'Orange Money Niger (Sans redirection)'),
        ('moov_ne_sans_redir', 'Moov Money Niger (Sans redirection)'),
        ('orange_ne_avec_redir', 'Orange Money Niger (Avec redirection)'),
        ('moov_ne_avec_redir', 'Moov Money Niger (Avec redirection)'),
        
        # Togo
        ('moov_tg_sans_redir', 'Moov Money Togo (Sans redirection)'),
        ('togocel_sans_redir', 'Togocel Money Togo (Sans redirection)'),
        ('moov_tg_avec_redir', 'Moov Money Togo (Avec redirection)'),
        ('togocel_avec_redir', 'Togocel Money Togo (Avec redirection)'),
        
        # Bénin
        ('moov_bj_sans_redir', 'Moov Money Bénin (Sans redirection)'),
        ('mtn_bj_sans_redir', 'MTN Mobile Money Bénin (Sans redirection)'),
        ('moov_bj_avec_redir', 'Moov Money Bénin (Avec redirection)'),
        ('mtn_bj_avec_redir', 'MTN Mobile Money Bénin (Avec redirection)'),
        
        # République Démocratique du Congo
        ('orange_cd_sans_redir', 'Orange Money RDC (Sans redirection)'),
        ('mtn_cd_sans_redir', 'MTN Mobile Money RDC (Sans redirection)'),
        ('airtel_cd_sans_redir', 'Airtel Money RDC (Sans redirection)'),
        ('orange_cd_avec_redir', 'Orange Money RDC (Avec redirection)'),
        ('mtn_cd_avec_redir', 'MTN Mobile Money RDC (Avec redirection)'),
        ('airtel_cd_avec_redir', 'Airtel Money RDC (Avec redirection)'),
        
        # Sénégal
        ('orange_sn_sans_redir', 'Orange Money Sénégal (Sans redirection)'),
        ('free_sn_sans_redir', 'Free Money Sénégal (Sans redirection)'),
        ('tigo_sn_sans_redir', 'Tigo Cash Sénégal (Sans redirection)'),
        ('orange_sn_avec_redir', 'Orange Money Sénégal (Avec redirection)'),
        ('free_sn_avec_redir', 'Free Money Sénégal (Avec redirection)'),
        ('tigo_sn_avec_redir', 'Tigo Cash Sénégal (Avec redirection)'),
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
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments', null=True, blank=True, verbose_name='Utilisateur')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments', null=True, blank=True, verbose_name='Commande')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Montant')
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES, verbose_name='Méthode de paiement')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='Statut')
    transaction_id = models.CharField(max_length=255, blank=True, null=True, verbose_name='ID de transaction')
    transaction_token = models.CharField(max_length=500, blank=True, null=True, verbose_name='Token de transaction')
    description = models.TextField(blank=True, null=True, verbose_name='Description')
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