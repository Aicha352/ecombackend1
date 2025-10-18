from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
from orders.models import Order
from payment.models import Payment
import json

User = get_user_model()

def management_home(request):
    """Page d'accueil unifiée de l'interface de gestion"""
    # Toujours afficher l'interface unifiée qui gère l'authentification côté client
    return render(request, 'management/unified_interface.html')

@login_required
def management_orders(request):
    """Page de gestion des commandes"""
    return render(request, 'management/unified_interface.html')

@csrf_exempt
def management_login(request):
    """API de connexion pour l'interface de gestion"""
    if request.method == 'GET':
        # Afficher le formulaire de connexion
        return render(request, 'management/login.html')
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
            password = data.get('password')
            
            user = authenticate(request, email=email, password=password)
            if user:
                login(request, user)
                return JsonResponse({
                    'success': True,
                    'user': {
                        'id': user.id,
                        'email': user.email,
                        'role': user.role,
                        'is_staff': user.is_staff
                    }
                })
            else:
                return JsonResponse({'success': False, 'error': 'Identifiants invalides'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

@csrf_exempt
def management_logout(request):
    """API de déconnexion pour l'interface de gestion"""
    logout(request)
    return JsonResponse({'success': True})

@csrf_exempt
def management_register(request):
    """API d'inscription pour l'interface de gestion"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email')
            password = data.get('password')
            password_confirm = data.get('password_confirm')
            
            if password != password_confirm:
                return JsonResponse({'success': False, 'error': 'Les mots de passe ne correspondent pas'})
            
            if User.objects.filter(email=email).exists():
                return JsonResponse({'success': False, 'error': 'Cet email est déjà utilisé'})
            
            # Créer l'utilisateur (rôle 'user' par défaut)
            user = User.objects.create_user(email=email, password=password)
            
            return JsonResponse({
                'success': True,
                'message': 'Utilisateur créé avec succès',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'role': user.role
                }
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})

# La vue management_dashboard a été supprimée car elle causait une boucle de redirection
# L'interface unifiée gère maintenant tout côté client

# Les vues management_products et management_orders ont été supprimées
# L'interface unifiée gère maintenant tout côté client
