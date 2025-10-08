from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'price', 'stock_quantity', 'category', 'brand', 'is_active', 'created_at']
    list_filter = ['is_active', 'category', 'brand', 'created_at', 'updated_at']
    search_fields = ['name', 'description', 'sku', 'category', 'brand']
    readonly_fields = ['id', 'sku', 'created_at', 'updated_at', 'image_preview']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations du produit', {
            'fields': ('id', 'name', 'description', 'price', 'stock_quantity', 'is_active')
        }),
        ('Détails', {
            'fields': ('category', 'brand', 'sku', 'image', 'image_preview')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        """Affiche un aperçu de l'image"""
        if obj.image:
            return f'<img src="{obj.image.url}" width="100" height="100" style="object-fit: cover;" />'
        return "Aucune image"
    image_preview.allow_tags = True
    image_preview.short_description = "Aperçu"
    
    actions = ['activate_products', 'deactivate_products', 'reset_stock', 'remove_images']
    
    def activate_products(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} produits activés.")
    activate_products.short_description = "Activer les produits sélectionnés"
    
    def deactivate_products(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} produits désactivés.")
    deactivate_products.short_description = "Désactiver les produits sélectionnés"
    
    def reset_stock(self, request, queryset):
        queryset.update(stock_quantity=0)
        self.message_user(request, f"Stock remis à zéro pour {queryset.count()} produits.")
    reset_stock.short_description = "Remettre le stock à zéro"
    
    def remove_images(self, request, queryset):
        """Supprime les images des produits sélectionnés"""
        count = 0
        for product in queryset:
            if product.image:
                product.image.delete(save=False)
                product.image = None
                product.save()
                count += 1
        self.message_user(request, f"Images supprimées pour {count} produits.")
    remove_images.short_description = "Supprimer les images"