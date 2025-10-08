from django.db import models
from django.contrib.auth import get_user_model
from products.models import Product

User = get_user_model()

class Cart(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='carts')
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name='Prix total')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, verbose_name='Panier actif')
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Panier'
        verbose_name_plural = 'Paniers'
    
    def __str__(self):
        return f"Panier #{self.id} - {self.user.email}"
    
    def calculate_total(self):
        """Calcule le prix total du panier"""
        total = 0
        for cart_product in self.cart_products.all():
            total += cart_product.product.price * cart_product.quantity
        self.total_price = total
        self.save()
        return total

class CartProducts(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='cart_products')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_products')
    quantity = models.PositiveIntegerField(default=1, verbose_name='Quantité')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('cart', 'product')
        verbose_name = 'Produit du panier'
        verbose_name_plural = 'Produits du panier'
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity} dans le panier #{self.cart.id}"
    
    @property
    def subtotal(self):
        """Calcule le sous-total pour ce produit"""
        return self.product.price * self.quantity