from django.db import models
from django.core.validators import MinValueValidator
from django.utils.text import slugify
import os

def product_image_upload_path(instance, filename):
    """Génère le chemin d'upload pour les images de produits"""
    name, ext = os.path.splitext(filename)
    return f'products/{slugify(instance.name)}/{slugify(name)}{ext}'

class Product(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, verbose_name='Nom du produit')
    description = models.TextField(blank=True, null=True, verbose_name='Description')
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.0)], verbose_name='Prix')
    stock_quantity = models.PositiveIntegerField(default=0, verbose_name='Quantité en stock')
    image = models.ImageField(upload_to=product_image_upload_path, blank=True, null=True, verbose_name='Image du produit')
    category = models.ForeignKey('category.Category', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Catégorie')
    brand = models.CharField(max_length=100, blank=True, null=True, verbose_name='Marque')
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name='Référence SKU')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, verbose_name='Actif')
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
    
    def __str__(self):
        return f"{self.name} - {self.price}€"
    
    def is_in_stock(self):
        """Vérifie si le produit est en stock"""
        return self.stock_quantity > 0
    
    def reduce_stock(self, quantity):
        """Réduit le stock du produit"""
        if self.stock_quantity >= quantity:
            self.stock_quantity -= quantity
            self.save()
            return True
        return False
    
    def add_stock(self, quantity):
        """Ajoute du stock au produit"""
        self.stock_quantity += quantity
        self.save()
        return True
    
    def save(self, *args, **kwargs):
        """Génère automatiquement le SKU si non fourni"""
        if not self.sku:
            self.sku = f"PRD-{self.id or 'NEW'}-{slugify(self.name)[:10].upper()}"
        super().save(*args, **kwargs)
    
    @property
    def image_url(self):
        """Retourne l'URL de l'image ou une image par défaut"""
        if self.image and hasattr(self.image, 'url'):
            return self.image.url
        return '/static/images/no-image.svg'