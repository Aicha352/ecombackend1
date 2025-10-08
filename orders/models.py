from django.db import models
from django.contrib.auth import get_user_model
from products.models import Product

User = get_user_model()

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('processing', 'En cours de traitement'),
        ('shipped', 'Expédié'),
        ('delivered', 'Livré'),
        ('cancelled', 'Annulé'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    order_date = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Commande'
        verbose_name_plural = 'Commandes'
    
    def __str__(self):
        return f"Commande #{self.id} - {self.user.email} - {self.get_status_display()}"
    
    def calculate_total(self):
        """Calcule le montant total de la commande"""
        total = 0
        for order_product in self.order_products.all():
            total += order_product.product.price * order_product.quantity
        self.total_amount = total
        self.save()
        return total

class OrderProduct(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='order_products')
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['order', 'product']
        verbose_name = 'Produit de commande'
        verbose_name_plural = 'Produits de commande'
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity} dans la commande #{self.order.id}"
    
    @property
    def subtotal(self):
        """Calcule le sous-total pour ce produit"""
        return self.product.price * self.quantity