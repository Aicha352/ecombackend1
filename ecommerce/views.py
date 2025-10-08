from django.shortcuts import render
from django.http import JsonResponse

def api_home(request):
    """Page d'accueil de l'API E-Commerce"""
    return render(request, 'api_home.html', {
        'title': 'API E-Commerce',
        'description': 'API REST pour la gestion des produits et commandes'
    })

def api_info(request):
    """Informations sur l'API"""
    return JsonResponse({
        'name': 'E-Commerce API',
        'version': '1.0.0',
        'description': 'API REST pour la gestion des produits et commandes',
        'endpoints': {
            'authentication': '/api/auth/',
            'products': '/api/products/',
            'orders': '/api/orders/',
            'documentation': '/api/docs/',
            'admin': '/admin/'
        },
        'features': [
            'Authentification JWT',
            'Gestion des produits avec images',
            'Gestion des commandes',
            'Système de rôles (user/admin)',
            'Documentation Swagger/OpenAPI'
        ]
    })
