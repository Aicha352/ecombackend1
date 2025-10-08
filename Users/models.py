from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from .manager import UserManager

class CustomUser(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('user', 'Utilisateur'),
        ('admin', 'Administrateur'),
    ]
    
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name='Numéro de téléphone')
    first_name = models.CharField(max_length=150, blank=True, verbose_name='Prénom')
    last_name = models.CharField(max_length=150, blank=True, verbose_name='Nom')
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    permissions = models.ManyToManyField(
        'Permission',
        related_name='users',
        through='UserPermission', 
        blank=True,
        through_fields=('user', 'permission')
    )
    
    objects = UserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    def __str__(self):
        return f"{self.email}"
    
    def get_full_name(self):
        """Retourne le nom complet de l'utilisateur"""
        return f"{self.first_name} {self.last_name}".strip() or self.email

class Permission(models.Model):
    code = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=255, unique=True)
    
    def __str__(self):
        return f"Permission - {self.code}"

class UserPermission(models.Model):  
    user = models.ForeignKey(
        'CustomUser',
        on_delete=models.CASCADE,
        related_name='user_permissions_through'  # Changé pour éviter les conflits
    )
    permission = models.ForeignKey(
        'Permission',
        on_delete=models.CASCADE,
        related_name='user_permissions'
    )
    attributed_at = models.DateTimeField(auto_now_add=True)
    attributed_by = models.ForeignKey(
        'CustomUser',
        on_delete=models.CASCADE,
        related_name='attributed_user_permissions',  
        null=True,
        blank=True,
        editable=False
    )
    
    class Meta:
        unique_together = ('user', 'permission')