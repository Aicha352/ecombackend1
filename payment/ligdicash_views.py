"""
Vues pour gérer les paiements via LigdiCash
"""
import requests
import json
import uuid
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import Transaction
from django.shortcuts import render


# Configuration LigdiCash (à ajouter dans settings.py ou .env)
LIGDICASH_API_KEY = os.environ.get('LIGDICASH_API_KEY', '')
LIGDICASH_API_TOKEN = os.environ.get('LIGDICASH_API_TOKEN', '')
LIGDICASH_API_URL = 'https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/create'
LIGDICASH_CONFIRM_URL = 'https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/confirm/'


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_payment_invoice(request):
    """
    Crée une facture de paiement LigdiCash et retourne l'URL de redirection
    """
    try:
        # Récupérer les données du panier
        cart_items = request.data.get('cart_items', [])
        customer_info = request.data.get('customer_info', {})
        total_amount = request.data.get('total_amount', 0)
        
        if not cart_items:
            return Response(
                {'error': 'Le panier est vide'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Générer un ID de transaction unique
        transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
        
        # Préparer les items pour LigdiCash
        invoice_items = []
        for item in cart_items:
            invoice_items.append({
                "name": item['name'],
                "description": item.get('description', f"Produit: {item['name']}"),
                "quantity": item['quantity'],
                "unit_price": int(float(item['price']) * 655.957),  # Convertir EUR en XOF (approximation)
                "total_price": int(float(item['price']) * item['quantity'] * 655.957)
            })
        
        # Convertir le montant total en XOF
        total_amount_xof = int(float(total_amount) * 655.957)
        
        # Préparer la requête pour LigdiCash
        ligdicash_payload = {
            "commande": {
                "invoice": {
                    "items": invoice_items,
                    "total_amount": total_amount_xof,
                    "devise": "XOF",
                    "description": f"Achat sur E-Commerce - Transaction {transaction_id}",
                    "customer": "",
                    "customer_firstname": customer_info.get('firstname', request.user.email.split('@')[0]),
                    "customer_lastname": customer_info.get('lastname', ''),
                    "customer_email": customer_info.get('email', request.user.email),
                    "external_id": "",
                    "otp": ""
                },
                "store": {
                    "name": "E-Commerce Platform",
                    "website_url": request.build_absolute_uri('/')
                },
                "actions": {
                    "cancel_url": request.build_absolute_uri('/management/?payment=cancelled'),
                    "return_url": request.build_absolute_uri('/management/?payment=success'),
                    "callback_url": request.build_absolute_uri('/api/payment/ligdicash/callback/')
                },
                "custom_data": {
                    "transaction_id": transaction_id,
                    "user_id": str(request.user.id)
                }
            }
        }
        
        # Envoyer la requête à LigdiCash
        headers = {
            'Apikey': LIGDICASH_API_KEY,
            'Authorization': f'Bearer {LIGDICASH_API_TOKEN}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(
            LIGDICASH_API_URL,
            headers=headers,
            json=ligdicash_payload,
            timeout=30
        )
        
        response_data = response.json()
        
        # Vérifier la réponse
        if response_data.get('response_code') == '00':
            # Créer une transaction dans la base de données
            transaction = Transaction.objects.create(
                transaction_id=uuid.UUID(hex=transaction_id.replace('TXN-', '0' * 20)),
                user=request.user,
                amount=total_amount,
                operator='LigdiCash',
                phone_number=customer_info.get('phone', ''),
                status='pending',
                transaction_url=response_data.get('response_text'),
                response_code=response_data.get('response_code'),
                source='web',
                description=f"Paiement de {total_amount}FCFA ({total_amount_xof} XOF)"
            )
            
            return Response({
                'success': True,
                'payment_url': response_data.get('response_text'),
                'token': response_data.get('token'),
                'transaction_id': transaction_id,
                'message': 'Facture créée avec succès'
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'error': response_data.get('response_text', 'Erreur lors de la création de la facture'),
                'wiki': response_data.get('wiki')
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except requests.RequestException as e:
        return Response({
            'success': False,
            'error': f'Erreur de connexion à LigdiCash: {str(e)}'
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except Exception as e:
        return Response({
            'success': False,
            'error': f'Erreur interne: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@csrf_exempt
@require_http_methods(["POST"])
def ligdicash_callback(request):
    """
    Endpoint de callback pour recevoir les notifications de LigdiCash
    """
    try:
        # Récupérer les données du callback
        if request.content_type == 'application/json':
            payload = json.loads(request.body)
        else:
            # application/x-www-form-urlencoded
            payload = request.POST.dict()
        
        # Extraire les informations importantes
        token = payload.get('token')
        transaction_id = payload.get('transaction_id')
        payment_status = payload.get('status')
        response_code = payload.get('response_code')
        
        # Logger les informations reçues
        print(f"[LigdiCash Callback] Token: {token}, Status: {payment_status}, Transaction ID: {transaction_id}")
        
        # Trouver la transaction dans la base de données
        try:
            # Essayer de trouver par transaction_id custom_data
            transactions = Transaction.objects.filter(
                description__contains=transaction_id
            )
            
            if transactions.exists():
                transaction = transactions.first()
                
                # Vérifier que la transaction n'a pas déjà été traitée
                if transaction.status == 'pending':
                    if payment_status == 'completed' and response_code == '00':
                        transaction.status = 'completed'
                        transaction.response_code = response_code
                        transaction.description += f" | Callback reçu: {payload.get('date', '')}"
                        transaction.save()
                        
                        print(f"[LigdiCash] Transaction {transaction_id} marquée comme complétée")
                        
                        # TODO: Ici vous pouvez ajouter la logique pour:
                        # - Créer la commande
                        # - Mettre à jour le stock
                        # - Envoyer un email de confirmation
                        # - etc.
                        
                    elif payment_status in ['failed', 'nocompleted']:
                        transaction.status = 'failed'
                        transaction.response_code = response_code
                        transaction.description += f" | Échec: {payload.get('description', '')}"
                        transaction.save()
                        
                        print(f"[LigdiCash] Transaction {transaction_id} marquée comme échouée")
                else:
                    print(f"[LigdiCash] Transaction {transaction_id} déjà traitée (status: {transaction.status})")
        
        except Transaction.DoesNotExist:
            print(f"[LigdiCash] Transaction {transaction_id} non trouvée dans la base de données")
        
        # Toujours retourner une réponse de succès pour que LigdiCash ne réessaye pas
        return JsonResponse({'status': 'success', 'message': 'Callback traité'})
        
    except Exception as e:
        print(f"[LigdiCash Callback Error] {str(e)}")
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def verify_transaction_status(request, token):
    """
    Vérifie le statut d'une transaction auprès de LigdiCash
    """
    try:
        headers = {
            'Apikey': LIGDICASH_API_KEY,
            'Authorization': f'Bearer {LIGDICASH_API_TOKEN}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(
            f'{LIGDICASH_CONFIRM_URL}?invoiceToken={token}',
            headers=headers,
            timeout=30
        )
        
        response_data = response.json()
        
        return Response({
            'success': True,
            'data': response_data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def payment_success(request):
    """Page de succès après paiement"""
    return render(request, 'payment/success.html')


def payment_cancelled(request):
    """Page d'annulation de paiement"""
    return render(request, 'payment/cancelled.html')

