from django.contrib import admin
from .models import Payment, Transaction

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'amount', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at', 'updated_at']
    search_fields = ['order__id', 'transaction_id', 'transaction_token']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Informations du paiement', {
            'fields': ('id', 'order', 'amount', 'payment_method', 'status')
        }),
        ('Détails de transaction', {
            'fields': ('transaction_id', 'transaction_token')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_completed', 'mark_as_failed', 'mark_as_pending']
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
        self.message_user(request, f"{queryset.count()} paiements marqués comme terminés.")
    mark_as_completed.short_description = "Marquer comme terminé"
    
    def mark_as_failed(self, request, queryset):
        queryset.update(status='failed')
        self.message_user(request, f"{queryset.count()} paiements marqués comme échoués.")
    mark_as_failed.short_description = "Marquer comme échoué"
    
    def mark_as_pending(self, request, queryset):
        queryset.update(status='pending')
        self.message_user(request, f"{queryset.count()} paiements marqués comme en attente.")
    mark_as_pending.short_description = "Marquer comme en attente"

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'user', 'amount', 'status', 'phone_number', 'date']
    list_filter = ['status', 'operator', 'date', 'source']
    search_fields = ['transaction_id', 'user__email', 'phone_number', 'response_code']
    readonly_fields = ['transaction_id', 'date']
    ordering = ['-date']
    
    fieldsets = (
        ('Informations de la transaction', {
            'fields': ('transaction_id', 'user', 'amount', 'status', 'phone_number')
        }),
        ('Détails de paiement', {
            'fields': ('operator', 'transaction_url', 'response_code', 'source', 'description')
        }),
        ('Dates', {
            'fields': ('date',),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_completed', 'mark_as_failed', 'mark_as_pending']
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
        self.message_user(request, f"{queryset.count()} transactions marquées comme terminées.")
    mark_as_completed.short_description = "Marquer comme terminé"
    
    def mark_as_failed(self, request, queryset):
        queryset.update(status='failed')
        self.message_user(request, f"{queryset.count()} transactions marquées comme échouées.")
    mark_as_failed.short_description = "Marquer comme échoué"
    
    def mark_as_pending(self, request, queryset):
        queryset.update(status='pending')
        self.message_user(request, f"{queryset.count()} transactions marquées comme en attente.")
    mark_as_pending.short_description = "Marquer comme en attente"