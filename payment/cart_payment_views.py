"""
Vues pour gérer les paiements depuis le panier
Crée automatiquement une commande avant de lancer le paiement
"""
import json
import requests
import uuid
import logging
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.db import transaction
from .models import Payment, Transaction
from orders.models import Order, OrderProduct
from products.models import Product

logger = logging.getLogger(__name__)


class CreateOrderAndPaymentView(APIView):
    """
    Crée une commande depuis le panier et lance le paiement
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        try:
            user = request.user
            cart_items = request.data.get('cart_items', [])
            payment_method = request.data.get('payment_method')
            phone_number = request.data.get('phone_number')
            otp = request.data.get('otp')
            
            logger.info(f"Création de commande et paiement - User: {user.id}, Items: {len(cart_items)}")
            
            # Validation du panier
            if not cart_items or len(cart_items) == 0:
                return Response(
                    {"detail": "Le panier est vide"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not payment_method:
                return Response(
                    {"detail": "payment_method est requis"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Déterminer si c'est un paiement avec ou sans redirection
            is_without_redirect = '_sans_redir' in payment_method
            
            # Récupérer les clés API
            api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
            api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
            
            if not api_key or not api_token:
                logger.error("Clés API Ligdicash non configurées")
                return Response(
                    {"detail": "Configuration API manquante"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # En-têtes pour Ligdicash
            headers = {
                'Apikey': api_key,
                'Authorization': f'Bearer {api_token}',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
            
            # URLs de callback
            base_url = request.build_absolute_uri('/')[:-1]
            callback_url = f"{base_url}/api/payment/callback/"
            return_url = f"{base_url}/management/?payment=success"
            cancel_url = f"{base_url}/management/?payment=cancel"
            
            # Générer un ID de transaction
            transaction_id = str(uuid.uuid4())
            
            # Préparer les items de la commande et calculer le total
            order_items = []
            total_amount = 0
            
            for cart_item in cart_items:
                product_id = cart_item.get('product_id')
                quantity = int(cart_item.get('quantity', 1))
                unit_price = float(cart_item.get('unit_price', 0))
                product_name = cart_item.get('product_name', 'Produit')
                product_description = cart_item.get('product_description', '')
                
                total_price = unit_price * quantity
                total_amount += total_price
                
                order_items.append({
                    "name": product_name,
                    "description": product_description[:255] if product_description else "",
                    "quantity": quantity,
                    "unit_price": int(unit_price),
                    "total_price": int(total_price)
                })
            
            # Créer la commande et le paiement dans une transaction atomique
            with transaction.atomic():
                # Créer la commande
                order = Order.objects.create(
                    user=user,
                    total_amount=total_amount,
                    status='pending'
                )
                
                # Ajouter les produits à la commande
                for cart_item in cart_items:
                    product_id = cart_item.get('product_id')
                    quantity = int(cart_item.get('quantity', 1))
                    
                    try:
                        product = Product.objects.get(id=product_id)
                        OrderProduct.objects.create(
                            order=order,
                            product=product,
                            quantity=quantity
                        )
                    except Product.DoesNotExist:
                        logger.error(f"Produit {product_id} non trouvé")
                
                # Créer le paiement
                payment = Payment.objects.create(
                    order=order,
                    amount=total_amount,
                    payment_method=payment_method,
                    status='pending',
                    transaction_token=transaction_id
                )
            
            if is_without_redirect:
                # ===== PAIEMENT SANS REDIRECTION =====
                logger.info("Traitement d'un paiement SANS redirection")
                
                if not phone_number:
                    return Response(
                        {"detail": "phone_number est requis pour les paiements sans redirection"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if not otp:
                    # Étape 1: Demander l'OTP
                    logger.info("Demande d'OTP pour le paiement sans redirection")
                    
                    # Appel à l'API pour obtenir l'OTP
                    otp_url = f"https://app.ligdicash.com/pay/v02/debitotp/{phone_number}/{int(total_amount)}"
                    
                    otp_response = requests.get(otp_url, headers=headers)
                    
                    if otp_response.status_code == 200:
                        otp_data = otp_response.json()
                        
                        if not otp_data.get('error'):
                            return Response({
                                "success": True,
                                "message": "Code OTP envoyé. Veuillez vérifier votre téléphone.",
                                "order_id": order.id,
                                "payment_id": payment.id,
                                "transaction_id": transaction_id,
                                "next_step": "validate_otp"
                            }, status=status.HTTP_200_OK)
                        else:
                            return Response({
                                "detail": otp_data.get('message', 'Erreur lors de l\'envoi de l\'OTP')
                            }, status=status.HTTP_400_BAD_REQUEST)
                    else:
                        return Response({
                            "detail": "Erreur lors de la demande d'OTP"
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
                else:
                    # Étape 2: Valider l'OTP et effectuer le paiement
                    logger.info("Validation de l'OTP et paiement")
                    
                    # Préparer les données pour la validation avec OTP
                    payment_data = {
                        "commande": {
                            "invoice": {
                                "items": order_items,
                                "total_amount": int(total_amount),
                                "devise": "XOF",
                                "description": f"Commande #{order.id}",
                                "customer": phone_number,
                                "customer_firstname": user.first_name or "",
                                "customer_lastname": user.last_name or "",
                                "customer_email": user.email,
                                "external_id": "",
                                "otp": otp
                            },
                            "store": {
                                "name": getattr(settings, 'LIGDICASH_SERVICE_NAME', 'E-Commerce Store'),
                                "website_url": getattr(settings, 'LIGDICASH_WEBSITE_URL', base_url)
                            },
                            "actions": {
                                "cancel_url": cancel_url,
                                "return_url": return_url,
                                "callback_url": callback_url
                            },
                            "custom_data": {}
                        }
                    }
                    
                    # Appel à l'API pour valider avec OTP
                    validate_url = "https://app.ligdicash.com/pay/v02/debitwallet/withotp"
                    
                    validate_response = requests.post(
                        validate_url,
                        headers=headers,
                        json=payment_data
                    )
                    
                    if validate_response.status_code == 200:
                        validate_data = validate_response.json()
                        
                        if validate_data.get('response_code') == '00':
                            # Paiement réussi
                            token = validate_data.get('token')
                            
                            # Mettre à jour le paiement
                            payment.status = 'completed'
                            payment.transaction_id = validate_data.get('transaction_id', transaction_id)
                            payment.transaction_token = token
                            payment.save()
                            
                            # Mettre à jour la commande
                            order.status = 'processing'
                            order.save()
                            
                            # Créer une transaction
                            transaction_obj = Transaction.objects.create(
                                transaction_id=transaction_id,
                                user=user,
                                amount=total_amount,
                                operator="LigdiCash",
                                phone_number=phone_number,
                                status="completed",
                                ligdicash_token=token,
                                response_code="00",
                                description=f"Paiement sans redirection - Commande #{order.id}",
                                items_data=cart_items
                            )
                            
                            return Response({
                                "success": True,
                                "message": "Paiement effectué avec succès",
                                "order_id": order.id,
                                "payment_id": payment.id,
                                "transaction_id": transaction_obj.transaction_id,
                                "token": token
                            }, status=status.HTTP_200_OK)
                        else:
                            # Paiement échoué
                            payment.status = 'failed'
                            payment.save()
                            
                            return Response({
                                "detail": validate_data.get('response_text', 'Erreur lors du paiement')
                            }, status=status.HTTP_400_BAD_REQUEST)
                    else:
                        payment.status = 'failed'
                        payment.save()
                        
                        return Response({
                            "detail": "Erreur lors de la validation du paiement"
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            else:
                # ===== PAIEMENT AVEC REDIRECTION =====
                logger.info("Traitement d'un paiement AVEC redirection")
                
                # Préparer les données pour LigdiCash
                payment_data = {
                    "commande": {
                        "invoice": {
                            "items": order_items,
                            "total_amount": int(total_amount),
                            "devise": "XOF",
                            "description": f"Commande #{order.id}",
                            "customer": "",
                            "customer_firstname": user.first_name or "",
                            "customer_lastname": user.last_name or "",
                            "customer_email": user.email,
                            "external_id": "",
                            "otp": ""
                        },
                        "store": {
                            "name": getattr(settings, 'LIGDICASH_SERVICE_NAME', 'E-Commerce Store'),
                            "website_url": getattr(settings, 'LIGDICASH_WEBSITE_URL', base_url)
                        },
                        "actions": {
                            "cancel_url": cancel_url,
                            "return_url": return_url,
                            "callback_url": callback_url
                        },
                        "custom_data": {}
                    }
                }
                
                # Appel à l'API LigdiCash
                create_url = "https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/create"
                
                create_response = requests.post(
                    create_url,
                    headers=headers,
                    json=payment_data
                )
                
                if create_response.status_code == 200:
                    create_data = create_response.json()
                    
                    if create_data.get('response_code') == '00':
                        # Succès - récupérer l'URL de paiement
                        payment_url = create_data.get('response_text')
                        token = create_data.get('token')
                        
                        # Mettre à jour le paiement
                        payment.transaction_token = token
                        payment.save()
                        
                        # Créer une transaction
                        transaction_obj = Transaction.objects.create(
                            transaction_id=transaction_id,
                            user=user,
                            amount=total_amount,
                            operator="LigdiCash",
                            phone_number="",
                            status="pending",
                            transaction_url=payment_url,
                            ligdicash_token=token,
                            response_code="00",
                            description=f"Paiement avec redirection - Commande #{order.id}",
                            items_data=cart_items
                        )
                        
                        return Response({
                            "success": True,
                            "message": "Lien de paiement généré avec succès",
                            "order_id": order.id,
                            "payment_id": payment.id,
                            "transaction_id": transaction_obj.transaction_id,
                            "payment_url": payment_url,
                            "token": token
                        }, status=status.HTTP_201_CREATED)
                    else:
                        # Erreur
                        payment.status = 'failed'
                        payment.save()
                        
                        return Response({
                            "detail": create_data.get('response_text', 'Erreur lors de la création du paiement')
                        }, status=status.HTTP_400_BAD_REQUEST)
                else:
                    payment.status = 'failed'
                    payment.save()
                    
                    return Response({
                        "detail": "Erreur lors de la création du paiement"
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except Exception as e:
            logger.error(f"Erreur lors de la création de la commande et du paiement: {str(e)}", exc_info=True)
            return Response({
                "detail": f"Erreur: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

