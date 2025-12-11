from django.db import models
from django.core.validators import MinValueValidator
from django.utils.text import slugify
import os

def product_image_upload_path(instance, filename):
    name, ext = os.path.splitext(filename)
    return f'products/{slugify(instance.name)}/{slugify(name)}{ext}'

class Product(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.0)])
    stock_quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to=product_image_upload_path, blank=True, null=True)
    category = models.ForeignKey('category.Category', on_delete=models.SET_NULL, null=True, blank=True)
    brand = models.CharField(max_length=100, blank=True, null=True)
    sku = models.CharField(max_length=50, unique=True, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Produit'
        verbose_name_plural = 'Produits'
    
    def __str__(self):
        return f"{self.name} - {self.price} FCFA"
    
    def is_in_stock(self):
        return self.stock_quantity > 0
    
    def reduce_stock(self, quantity):
        if self.stock_quantity >= quantity:
            self.stock_quantity -= quantity
            self.save()
            return True
        return False
    
    def add_stock(self, quantity):
        self.stock_quantity += quantity
        self.save()
        return True
    
    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = f"PRD-{self.id or 'NEW'}-{slugify(self.name)[:10].upper()}"
        super().save(*args, **kwargs)
    
    @property
    def image_url(self):
        if self.image and hasattr(self.image, 'url'):
            return self.image.url
        return '/static/images/no-image.svg'