from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView, TokenBlacklistView, TokenObtainPairView
from djoser.views import UserViewSet
from ecommerce.auth_views import (
    CustomTokenObtainPairView,
    CustomTokenRefreshView, 
    CustomTokenVerifyView
)
from .views import (
    UserLogout,
    UserProfileUpdateView
)
from .auth_views import UserRegisterView

urlpatterns = [
    # Routes d'authentification JWT personnalisées
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', CustomTokenVerifyView.as_view(), name='token_verify'),
    path('auth/logout/', UserLogout.as_view(), name='custom_logout'),
    
    # Route d'inscription personnalisée
    path('auth/register/', UserRegisterView.as_view(), name='user_register'),
    
    # Route de mise à jour du profil
    path('profile/', UserProfileUpdateView.as_view(), name='user_profile_update'),
]