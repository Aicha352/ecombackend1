"""
Vues d'authentification personnalisées pour Swagger
"""
from rest_framework_simplejwt.views import (
    TokenObtainPairView, 
    TokenRefreshView, 
    TokenVerifyView
)
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from drf_spectacular.utils import extend_schema, extend_schema_view
from drf_spectacular.types import OpenApiTypes


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Serializer personnalisé qui ajoute les informations utilisateur au token"""
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Ajouter les informations utilisateur à la réponse
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'phone_number': self.user.phone_number,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'role': self.user.role,
            'is_staff': self.user.is_staff,
        }
        
        return data


@extend_schema(
    summary="Connexion utilisateur",
    description="Connecte un utilisateur et retourne les tokens d'accès et de rafraîchissement avec les informations utilisateur",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'email': {
                    'type': 'string',
                    'format': 'email',
                    'description': 'Email de l\'utilisateur'
                },
                'password': {
                    'type': 'string',
                    'description': 'Mot de passe de l\'utilisateur'
                }
            },
            'required': ['email', 'password']
        }
    },
    responses={
        200: {
            'description': 'Connexion réussie',
            'content': {
                'application/json': {
                    'example': {
                        'access': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...',
                        'refresh': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...',
                        'user': {
                            'id': 1,
                            'email': 'user@example.com',
                            'role': 'user',
                            'is_staff': False
                        }
                    }
                }
            }
        },
        401: {
            'description': 'Identifiants invalides',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'No active account found with the given credentials'
                    }
                }
            }
        }
    }
)
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@extend_schema(
    summary="Rafraîchir le token",
    description="Renouvelle le token d'accès en utilisant le refresh token",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'refresh': {
                    'type': 'string',
                    'description': 'Refresh token valide'
                }
            },
            'required': ['refresh']
        }
    },
    responses={
        200: {
            'description': 'Token renouvelé avec succès',
            'content': {
                'application/json': {
                    'example': {
                        'access': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...'
                    }
                }
            }
        },
        401: {
            'description': 'Refresh token invalide',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'Token is invalid or expired'
                    }
                }
            }
        }
    }
)
class CustomTokenRefreshView(TokenRefreshView):
    pass

@extend_schema(
    summary="Vérifier le token",
    description="Vérifie la validité d'un token d'accès",
    tags=['Authentication'],
    request={
        'application/json': {
            'type': 'object',
            'properties': {
                'token': {
                    'type': 'string',
                    'description': 'Token à vérifier'
                }
            },
            'required': ['token']
        }
    },
    responses={
        200: {
            'description': 'Token valide',
            'content': {
                'application/json': {
                    'example': {}
                }
            }
        },
        401: {
            'description': 'Token invalide',
            'content': {
                'application/json': {
                    'example': {
                        'detail': 'Token is invalid or expired'
                    }
                }
            }
        }
    }
)
class CustomTokenVerifyView(TokenVerifyView):
    pass

