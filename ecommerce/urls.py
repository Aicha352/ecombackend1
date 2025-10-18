from django.contrib import admin
from django.urls import path,include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from . import views
from . import management_views



urlpatterns = [
    # Page d'accueil
    path('', views.api_home, name='api_home'),
    path('api/info/', views.api_info, name='api_info'),
    
           # Interface de gestion unifiée
           path('management/', management_views.management_home, name='management_home'),
           path('management/login/', management_views.management_login, name='management_login'),
           path('management/logout/', management_views.management_logout, name='management_logout'),
           path('management/register/', management_views.management_register, name='management_register'),
           path('management/orders/', management_views.management_orders, name='management_orders'),
    
    # Admin Django
    path('admin/', admin.site.urls),
    
    # API Endpoints
    path('api/', include('Users.urls')),
    path('api/', include('orders.urls')),
    path('api/', include('products.urls')),
    path('api/', include('category.urls')),
    path('api/', include('cart.urls')),
    path('api/', include('payment.urls')),
    
    # Documentation API
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Configuration pour servir les fichiers statiques et médias en développement
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    