"""
Vues d'authentification personnalisées pour Swagger
"""
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import serializers
from djoser.views import UserViewSet
from djoser.serializers import UserCreateSerializer
from drf_spectacular.utils import extend_schema, extend_schema_view
from drf_spectacular.types import OpenApiTypes
from .models import CustomUser


class CustomUserCreateSerializer(serializers.ModelSerializer):
    """Serializer personnalisé pour l'inscription avec téléphone"""
    password = serializers.CharField(write_only=True, min_length=4)
    
    class Meta:
        model = CustomUser
        fields = ['email', 'password', 'phone_number', 'first_name', 'last_name', 'role']
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user

@extend_schema(
    summary="Inscription utilisateur",
    description="Crée un nouveau compte utilisateur avec numéro de téléphone",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'email': {
                    'type': 'string',
                    'format': 'email',
                    'description': 'Email de l\'utilisateur',
                    'example': 'user@example.com'
                },
                'password': {
                    'type': 'string',
                    'description': 'Mot de passe (minimum 4 caractères)',
                    'example': 'password123'
                },
                'phone_number': {
                    'type': 'string',
                    'description': 'Numéro de téléphone (format: +226XXXXXXXXXX) - Optionnel',
                    'example': '+2260123456789'
                },
                'first_name': {
                    'type': 'string',
                    'description': 'Prénom (optionnel)',
                    'example': 'Jean'
                },
                'last_name': {
                    'type': 'string',
                    'description': 'Nom (optionnel)',
                    'example': 'Dupont'
                },
                'role': {
                    'type': 'string',
                    'description': 'Rôle de l\'utilisateur',
                    'enum': ['user', 'admin'],
                    'example': 'user'
                }
            },
            'required': ['email', 'password']
        }
    },
    responses={
        201: {
            'description': 'Utilisateur créé avec succès',
            'content': {
                'application/json': {
                    'example': {
                        'id': 1,
                        'email': 'user@example.com',
                        'phone_number': '+2260123456789',
                        'first_name': 'Jean',
                        'last_name': 'Dupont',
                        'role': 'user',
                        'is_active': True,
                        'is_staff': False,
                        'message': 'Utilisateur créé avec succès'
                    }
                }
            }
        },
        400: {
            'description': 'Données invalides',
            'content': {
                'application/json': {
                    'example': {
                        'email': ['This field is required.'],
                        'phone_number': ['This field is required.']
                    }
                }
            }
        }
    }
)
class UserRegisterView(APIView):
    """
    Vue pour l'inscription d'un nouvel utilisateur avec numéro de téléphone
    """
    permission_classes = [AllowAny]
    
    def post(self, request, *args, **kwargs):
        serializer = CustomUserCreateSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'id': user.id,
                'email': user.email,
                'phone_number': user.phone_number,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role,
                'is_active': user.is_active,
                'is_staff': user.is_staff,
                'message': 'Utilisateur créé avec succès'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
