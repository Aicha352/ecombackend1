from django.contrib import admin
from .models import Cart, CartProducts

class CartProductsInline(admin.TabularInline):
    model = CartProducts
    extra = 0
    fields = ['product', 'quantity', 'subtotal']
    readonly_fields = ['subtotal']

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'total_price', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at', 'updated_at']
    search_fields = ['user__email', 'id']
    readonly_fields = ['id', 'total_price', 'created_at', 'updated_at']
    inlines = [CartProductsInline]
    
    fieldsets = (
        ('Informations du panier', {
            'fields': ('id', 'user', 'total_price', 'is_active')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['activate_carts', 'deactivate_carts', 'recalculate_totals']
    
    def activate_carts(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} paniers activés.")
    activate_carts.short_description = "Activer les paniers sélectionnés"
    
    def deactivate_carts(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} paniers désactivés.")
    deactivate_carts.short_description = "Désactiver les paniers sélectionnés"
    
    def recalculate_totals(self, request, queryset):
        for cart in queryset:
            cart.calculate_total()
        self.message_user(request, f"Totaux recalculés pour {queryset.count()} paniers.")
    recalculate_totals.short_description = "Recalculer les totaux"

@admin.register(CartProducts)
class CartProductsAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'subtotal']
    list_filter = ['cart__is_active', 'product__name']
    search_fields = ['cart__id', 'product__name']
    readonly_fields = ['subtotal']