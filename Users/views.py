from rest_framework.views import APIView
from rest_framework import serializers
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db import models
from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from drf_spectacular.utils import extend_schema, extend_schema_view
from drf_spectacular.types import OpenApiTypes
from .models import CustomUser


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer pour mettre à jour le profil utilisateur"""
    
    class Meta:
        model = CustomUser
        fields = ['phone_number', 'first_name', 'last_name']
    
    def validate_phone_number(self, value):
        """Valider le format du numéro de téléphone"""
        if value and not value.startswith('+'):
            raise serializers.ValidationError("Le numéro de téléphone doit commencer par + (ex: +2260123456789)")
        return value


@extend_schema(
    summary="Déconnexion utilisateur",
    description="Déconnecte l'utilisateur en invalidant son refresh token",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'refresh': {
                    'type': 'string',
                    'description': 'Refresh token à invalider',
                    'example': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...'
                }
            },
            'required': ['refresh']
        }
    },
    responses={
        205: {
            'description': 'Déconnexion réussie',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'Déconnexion réussie.'
                    }
                }
            }
        },
        400: {
            'description': 'Token manquant ou invalide',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'Refresh token manquant.'
                    }
                }
            }
        },
        401: {
            'description': 'Token invalide ou déjà blacklisté',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'Token invalide ou déjà blacklisté.'
                    }
                }
            }
        }
    }
)
class UserLogout(APIView): 
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response({"detail": "Refresh token manquant."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"detail": "Déconnexion réussie."}, status=status.HTTP_205_RESET_CONTENT)

        except TokenError:
            return Response({"detail": "Token invalide ou déjà blacklisté."}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    summary="Mettre à jour le profil utilisateur",
    description="Permet à l'utilisateur de mettre à jour son numéro de téléphone et ses informations personnelles",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'phone_number': {
                    'type': 'string',
                    'description': 'Numéro de téléphone (format: +226XXXXXXXXXX)',
                    'example': '+2260123456789'
                },
                'first_name': {
                    'type': 'string',
                    'description': 'Prénom',
                    'example': 'Jean'
                },
                'last_name': {
                    'type': 'string',
                    'description': 'Nom',
                    'example': 'Dupont'
                }
            }
        }
    },
    responses={
        200: {
            'description': 'Profil mis à jour avec succès',
            'content': {
                'application/json': {
                    'example': {
                        'success': True,
                        'user': {
                            'id': 1,
                            'email': 'user@example.com',
                            'phone_number': '+2260123456789',
                            'first_name': 'Jean',
                            'last_name': 'Dupont',
                            'role': 'user'
                        },
                        'message': 'Profil mis à jour avec succès'
                    }
                }
            }
        },
        400: {
            'description': 'Données invalides'
        }
    }
)
class UserProfileUpdateView(APIView):
    """Vue pour mettre à jour le profil utilisateur"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Récupérer le profil de l'utilisateur"""
        user = request.user
        return Response({
            'success': True,
            'user': {
                'id': user.id,
                'email': user.email,
                'phone_number': user.phone_number,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role,
                'is_staff': user.is_staff
            }
        }, status=status.HTTP_200_OK)
    
    def patch(self, request):
        """Mettre à jour le profil de l'utilisateur"""
        user = request.user
        serializer = UserProfileUpdateSerializer(user, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                'success': True,
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'phone_number': user.phone_number,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'role': user.role,
                    'is_staff': user.is_staff
                },
                'message': 'Profil mis à jour avec succès'
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)