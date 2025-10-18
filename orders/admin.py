from django.contrib import admin
from .models import Order, OrderProduct

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'order_date', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'order_date', 'created_at']
    search_fields = ['user__email', 'id']
    readonly_fields = ['id', 'order_date', 'created_at', 'updated_at', 'total_amount']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('id', 'user', 'order_date', 'status', 'total_amount')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(OrderProduct)
class OrderProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'product', 'quantity', 'subtotal', 'created_at']
    list_filter = ['created_at']
    search_fields = ['order__id', 'product__name']
    readonly_fields = ['id', 'subtotal', 'created_at']
    ordering = ['-created_at']
    
    def subtotal(self, obj):
        return f"{obj.subtotal:.2f}FCFA"
    subtotal.short_description = 'Sous-total'