from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, Permission, UserPermission


class UserPermissionInline(admin.TabularInline):
    model = UserPermission
    fk_name = 'user'  # Spécifie quelle ForeignKey utiliser
    extra = 0
    fields = ('permission', 'attributed_at')
    readonly_fields = ('attributed_at', 'attributed_by')

    def save_model(self, request, obj, form, change):
        if not change:  # Si c'est une création
            obj.attributed_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('email', 'phone_number', 'full_name', 'role', 'is_active', 'is_staff', 'last_login')
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser')
    search_fields = ('email', 'phone_number', 'first_name', 'last_name')
    ordering = ('email',)
    filter_horizontal = ()
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Informations personnelles'), {
            'fields': ('phone_number', 'first_name', 'last_name'),
        }),
        (_('Role & Permissions'), {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser', 'groups'),
        }),
        (_('Important dates'), {'fields': ('last_login',)}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'phone_number', 'first_name', 'last_name', 'role', 'password1', 'password2'),
        }),
    )
    
    inlines = [UserPermissionInline]
    
    def full_name(self, obj):
        """Affiche le nom complet"""
        return obj.get_full_name()
    full_name.short_description = 'Nom complet'


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('code', 'description')
    search_fields = ('code', 'description')
    list_filter = ('code',)
    ordering = ('code',)


@admin.register(UserPermission)
class UserPermissionAdmin(admin.ModelAdmin):
    list_display = ('user', 'permission', 'attributed_at', 'attributed_by')
    list_filter = ('attributed_at', 'permission')
    search_fields = ('user__email', 'permission__code')
    readonly_fields = ('attributed_at', 'attributed_by')
    ordering = ('-attributed_at',)

    def save_model(self, request, obj, form, change):
        if not change:  # Si c'est une création
            obj.attributed_by = request.user
        super().save_model(request, obj, form, change)