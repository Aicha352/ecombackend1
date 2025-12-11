"""
Vues pour gérer les paiements avec et sans redirection via LigdiCash
"""
import json
import requests
import uuid
import logging
import traceback
import time
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q
from datetime import datetime
from .models import Payment, Transaction
from orders.models import Order
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample

logger = logging.getLogger(__name__)


class CreatePaymentView(APIView):
    """
    Vue pour créer un paiement avec ou sans redirection selon le moyen choisi
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Créer un paiement",
        description="Crée un paiement avec ou sans redirection selon le moyen de paiement choisi. L'order_id est optionnel - vous pouvez créer un paiement sans commande en spécifiant le montant.",
        tags=['Payments'],
        request={
            'application/json': {
                'example': {
                    "order_id": 1,
                    "amount": 5000,
                    "payment_method": "orange_bf_sans_redir",
                    "phone_number": "22670123456",
                    "otp": "123456",
                    "description": "Recharge compte"
                }
            }
        }
    )
    def post(self, request):
        try:
            user = request.user
            order_id = request.data.get('order_id')
            amount = request.data.get('amount')
            payment_method = request.data.get('payment_method')
            phone_number = request.data.get('phone_number')
            otp = request.data.get('otp')  # Pour les paiements sans redirection
            description = request.data.get('description', '')
            
            logger.info(f"Création de paiement - User: {user.id}, Order: {order_id}, Method: {payment_method}, Amount: {amount}")
            
            # Validation des données
            if not payment_method:
                return Response(
                    {"detail": "payment_method est requis"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Gérer le cas avec commande
            order = None
            if order_id:
                try:
                    order = Order.objects.get(id=order_id, user=user)
                    amount = order.total_amount  # Utiliser le montant de la commande
                except Order.DoesNotExist:
                    return Response(
                        {"detail": "Commande non trouvée"},
                        status=status.HTTP_404_NOT_FOUND
                    )
            else:
                # Paiement sans commande - le montant est requis
                if not amount:
                    return Response(
                        {"detail": "amount est requis quand order_id n'est pas fourni"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                try:
                    amount = float(amount)
                    if amount <= 0:
                        return Response(
                            {"detail": "Le montant doit être positif"},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except (ValueError, TypeError):
                    return Response(
                        {"detail": "Montant invalide"},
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
            callback_url = f"https://8zszxhct-8000.uks1.devtunnels.ms/api/payment/callback/"
            return_url = f"https://8zszxhct-3000.uks1.devtunnels.ms/management/?payment=success"
            cancel_url = f"https://8zszxhct-3000.uks1.devtunnels.ms/management/?payment=cancel"
            
            # Générer un ID de transaction
            transaction_id = str(uuid.uuid4())
            
            # Préparer les items de la transaction
            order_items = []
            order_items.append({
                "name": description or "Paiement",
                "description": description or f"Paiement de {amount} FCFA",
                "quantity": 1,
                "unit_price": int(amount),
                "total_price": int(amount)
            })
            
            if is_without_redirect:
                # ===== PAIEMENT SANS REDIRECTION =====
                logger.info("Traitement d'un paiement SANS redirection")
                
                if not phone_number:
                    return Response(
                        {"detail": "phone_number est requis pour les paiements sans redirection"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if not otp:
                    # Étape 1: Instructions pour générer l'OTP (Orange) ou approuver (Moov)
                    logger.info("Préparation instructions pour paiement sans redirection")
                    
                    # Créer un paiement en attente
                    payment = Payment.objects.create(
                        user=user,
                        order=None,
                        amount=amount,
                        payment_method=payment_method,
                        status='pending',
                        transaction_token=transaction_id,
                        transaction_id=phone_number,  # Stocker le numéro pour la validation
                        description=description
                    )
                    
                    logger.info(f"Paiement créé: ID={payment.id}, Amount={amount}, Phone={phone_number}")
                    
                    # Instructions différentes selon l'opérateur
                    if "orange" in payment_method.lower():
                        # Orange Money - Génération OTP manuelle par le client
                        logger.info("=== INSTRUCTIONS ORANGE MONEY (GÉNÉRATION OTP MANUELLE) ===")
                        
                        # Calculer le montant avec frais (2.5%)
                        frais_percentage = 2.5
                        montant_avec_frais = int(amount * (1 + frais_percentage / 100))
                        frais = montant_avec_frais - int(amount)
                        
                        ussd_code = f"*144*4*6*{montant_avec_frais}#"
                        
                        logger.info(f"📱 Instructions Orange Money pour {phone_number}")
                        logger.info(f"💰 Montant avec frais: {montant_avec_frais} FCFA")
                        logger.info(f"🔢 Code USSD: {ussd_code}")
                        
                        return Response({
                            "success": True,
                            "message": "Veuillez générer un code OTP sur votre téléphone Orange Money",
                            "payment_id": payment.id,
                            "transaction_id": transaction_id,
                            "phone_number": phone_number,
                            "amount": int(amount),
                            "amount_with_fees": montant_avec_frais,
                            "fees": frais,
                            "fees_percentage": frais_percentage,
                            "operator": "Orange Money",
                            "ussd_code": ussd_code,
                            "instructions": [
                                f"1. Composez {ussd_code} sur votre téléphone Orange Money",
                                "2. Entrez votre code secret Orange Money",
                                "3. Vous recevrez un code OTP à 6 chiffres par SMS",
                                f"4. Le montant à confirmer est {montant_avec_frais} FCFA (montant: {int(amount)} FCFA + frais: {frais} FCFA)",
                                "5. Utilisez ce code dans l'étape suivante avec /api/payment/verify/"
                            ],
                            "next_step": "validate_otp",
                            "important": f"⚠️ Générez l'OTP pour {montant_avec_frais} FCFA (et non {int(amount)} FCFA) pour inclure les frais"
                        }, status=status.HTTP_200_OK)
                    
                    elif "moov" in payment_method.lower():
                        # Moov Money - Initiation directe avec /straight/checkout-invoice/create
                        logger.info("=== INITIATION PAIEMENT MOOV MONEY ===")
                        
                        # Vérifier que le numéro est valide pour Moov
                        if not phone_number.startswith('226'):
                            logger.error(f"❌ Numéro invalide pour Moov: {phone_number}")
                            return Response({
                                "detail": "Le numéro de téléphone doit commencer par 226 pour Moov Money"
                            }, status=status.HTTP_400_BAD_REQUEST)
                        
                        # Vérifier le montant minimum pour Moov
                        if int(amount) < 10:
                            logger.error(f"❌ Montant trop faible pour Moov: {amount}")
                            return Response({
                                "detail": "Le montant minimum pour Moov Money est de 10 FCFA"
                            }, status=status.HTTP_400_BAD_REQUEST)
                        
                        # Calculer le montant avec frais (2.5%)
                        frais_percentage = 2.5
                        montant_avec_frais = int(amount * (1 + frais_percentage / 100))
                        frais = montant_avec_frais - int(amount)
                        
                        # Préparer les données pour Moov selon la doc officielle
                        moov_payment_data = {
                            "commande": {
                                "invoice": {
                                    "items": order_items,
                                    "total_amount": int(amount),  # Montant SANS frais pour l'API
                                    "devise": "XOF",
                                    "description": description or "Paiement Moov Money",
                                    "customer": phone_number,
                                    "customer_firstname": user.first_name if user.first_name else "Client",
                                    "customer_lastname": user.last_name if user.last_name else "Moov",
                                    "customer_email": user.email if user.email else "client@example.com",
                                    "external_id": "",
                                    "otp": ""  # Vide pour Moov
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
                        "custom_data": [
                            {
                                "payment_id": str(payment.id)
                            },
                            {
                                "transaction_id": str(transaction_id)
                            }
                        ]
                            }
                        }
                        
                        # Appel à l'API Moov Money
                        moov_url = "https://app.ligdicash.com/pay/v01/straight/checkout-invoice/create"
                        
                        logger.info("=" * 80)
                        logger.info("📤 INITIATION PAIEMENT MOOV MONEY")
                        logger.info("=" * 80)
                        logger.info(f"🔗 URL: {moov_url}")
                        logger.info(f"📦 Données envoyées:")
                        logger.info(json.dumps(moov_payment_data, indent=2, ensure_ascii=False))
                        
                        moov_response = requests.post(
                            moov_url,
                            headers=headers,
                            json=moov_payment_data
                        )
                        
                        logger.info("=" * 80)
                        logger.info("📥 RÉPONSE MOOV MONEY")
                        logger.info("=" * 80)
                        logger.info(f"📊 Status HTTP: {moov_response.status_code}")
                        logger.info(f"📝 Réponse complète:")
                        try:
                            moov_json = moov_response.json()
                            logger.info(json.dumps(moov_json, indent=2, ensure_ascii=False))
                        except:
                            logger.info(moov_response.text)
                        logger.info("=" * 80)
                        
                        if moov_response.status_code == 200:
                            moov_data = moov_response.json()
                            
                            if moov_data.get('response_code') == '00':
                                # Succès - récupérer le token
                                token = moov_data.get('token')
                                
                                # Mettre à jour le paiement
                                payment.transaction_token = token
                                payment.save()
                                
                                logger.info(f"✅ Paiement Moov initié avec succès - Token: {token}")
                                
                                return Response({
                                    "success": True,
                                    "message": "Paiement Moov Money initié avec succès. Vous allez recevoir un SMS de confirmation.",
                                    "payment_id": payment.id,
                                    "transaction_id": transaction_id,
                                    "token": token,
                                    "phone_number": phone_number,
                                    "amount": int(amount),
                                    "amount_with_fees": montant_avec_frais,
                                    "fees": frais,
                                    "fees_percentage": frais_percentage,
                                    "operator": "Moov Money",
                                    "ussd_code": "*555*6#",
                                    "instructions": [
                                        "1. Vous allez recevoir un SMS sur votre téléphone Moov Money",
                                        "2. Composez *555*6# sur votre téléphone pour confirmer le paiement",
                                        f"3. Le montant à confirmer est {montant_avec_frais} FCFA (montant: {int(amount)} FCFA + frais: {frais} FCFA)",
                                        "4. Après confirmation USSD, utilisez /api/payment/verify/ avec 'otp': 'confirmed' pour vérifier le statut"
                                    ],
                                    "next_step": "confirm_payment",
                                    "info": "Moov Money utilise une confirmation USSD (*555*6#)",
                                    "important": f"⚠️ Le montant à confirmer est {montant_avec_frais} FCFA (incluant les frais de {frais_percentage}%)"
                                }, status=status.HTTP_200_OK)
                            else:
                                # Erreur Moov
                                payment.status = 'failed'
                                payment.save()
                                
                                logger.error(f"❌ Erreur Moov Code07: {moov_data}")
                                logger.error(f"❌ Détails de l'erreur:")
                                logger.error(f"   - Response Code: {moov_data.get('response_code')}")
                                logger.error(f"   - Response Text: {moov_data.get('response_text')}")
                                logger.error(f"   - Description: {moov_data.get('description')}")
                                logger.error(f"   - Token reçu: {moov_data.get('token')}")
                                logger.error(f"   - Wiki: {moov_data.get('wiki')}")
                                
                                # Diagnostic Code07
                                code07_reasons = [
                                    "1. Le numéro de téléphone n'est pas associé à un compte Moov Money actif",
                                    "2. Le compte Moov Money n'a pas suffisamment de fonds",
                                    "3. Le service Moov Money n'est pas disponible sur ce numéro",
                                    "4. Les informations client (nom, email) ne sont pas valides",
                                    "5. Le montant est en dehors des limites autorisées",
                                    "6. Le compte marchand LigdiCash n'est pas configuré pour Moov Money"
                                ]
                                
                                return Response({
                                    "detail": f"Erreur Moov Money (Code07): {moov_data.get('response_text', 'Erreur inconnue')}",
                                    "response_code": moov_data.get('response_code'),
                                    "moov_response": moov_data,
                                    "diagnostic": "Causes possibles du Code07:",
                                    "possible_causes": code07_reasons,
                                    "suggestions": [
                                        "Vérifiez que le numéro 22653473784 est bien un compte Moov Money actif",
                                        "Assurez-vous que le compte a suffisamment de fonds",
                                        "Testez avec un autre numéro Moov Money",
                                        "Contactez le support LigdiCash pour vérifier la configuration Moov"
                                    ]
                                }, status=status.HTTP_400_BAD_REQUEST)
                        else:
                            payment.status = 'failed'
                            payment.save()
                            
                            logger.error(f"❌ Erreur HTTP Moov: {moov_response.status_code} - {moov_response.text}")
                            
                            return Response({
                                "detail": "Erreur lors de l'initiation du paiement Moov Money",
                                "status_code": moov_response.status_code,
                                "response": moov_response.text[:200]
                            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
                    else:
                        # Autres opérateurs
                        return Response({
                            "success": True,
                            "message": "Paiement créé. Veuillez fournir le code OTP ou l'approbation.",
                            "payment_id": payment.id,
                            "transaction_id": transaction_id,
                            "phone_number": phone_number,
                            "amount": int(amount),
                            "next_step": "validate_otp"
                        }, status=status.HTTP_200_OK)
                
                else:
                    # Si l'OTP est fourni, rediriger vers l'endpoint de vérification
                    return Response({
                        "detail": "Pour valider avec OTP, utilisez l'endpoint /api/payment/verify/",
                        "info": "N'incluez pas 'otp' dans /api/payment/create/"
                    }, status=status.HTTP_400_BAD_REQUEST)
            
            else:
                # ===== PAIEMENT AVEC REDIRECTION =====
                logger.info("Traitement d'un paiement AVEC redirection")
                
                # Créer le paiement en attente
                payment = Payment.objects.create(
                    user=user,
                    order=None,
                    amount=amount,
                    payment_method=payment_method,
                    status='pending',
                    transaction_token=transaction_id,
                    description=description
                )
                
                # Préparer les données pour LigdiCash
                payment_description = description or "Paiement"
                payment_data = {
                    "commande": {
                        "invoice": {
                            "items": order_items,
                            "total_amount": int(amount),
                            "devise": "XOF",
                            "description": payment_description,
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
                        "custom_data": [
                            {
                                "payment_id": str(payment.id)
                            }
                        ]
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
                        transaction_description = f"Paiement avec redirection - {description or 'Paiement'}"
                        transaction = Transaction.objects.create(
                            transaction_id=transaction_id,
                            user=user,
                            amount=amount,
                            operator="LigdiCash",
                            phone_number="",
                            status="pending",
                            transaction_url=payment_url,
                            ligdicash_token=token,
                            response_code="00",
                            description=transaction_description
                        )
                        
                        return Response({
                            "success": True,
                            "message": "Lien de paiement généré avec succès",
                            "payment_id": payment.id,
                            "transaction_id": transaction.transaction_id,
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
            logger.error(f"Erreur lors de la création du paiement: {str(e)}", exc_info=True)
            return Response({
                "detail": f"Erreur: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PaymentCallbackView(APIView):
    """
    Endpoint de callback pour recevoir les notifications de paiement
    """
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="Callback de paiement",
        description="Endpoint pour recevoir les notifications de paiement de LigdiCash",
        tags=['Payments']
    )
    def post(self, request):
        logger.info("===== Callback de paiement reçu =====")
        logger.info(f"Data complète: {json.dumps(request.data, indent=2, ensure_ascii=False)}")
        
        try:
            data = request.data
            
            # Extraire les informations selon la doc LigdiCash
            response_code = data.get("response_code")  # "00" ou "01"
            token = data.get("token")  # Identifiant unique de la transaction
            response_text = data.get("response_text")  # Message de réponse
            date = data.get("date")  # Date de la transaction
            description = data.get("description")  # Description
            transaction_status = data.get("status")  # completed, pending, nocompleted
            custom_data = data.get("custom_data", [])  # Tableau d'objets
            montant = data.get("montant")  # Montant (integer)
            amount = data.get("amount")  # Montant (integer)
            operator_id = data.get("operator_id")  # ID opérateur
            operator_name = data.get("operator_name")  # Nom opérateur
            customer = data.get("customer")  # Numéro de téléphone
            external_id = data.get("external_id")  # ID externe
            request_id = data.get("request_id")  # ID de la requête
            transaction_id_ligdicash = data.get("transaction_id")  # ID transaction LigdiCash
            
            logger.info(f"Response code: {response_code}, Status: {transaction_status}, Token: {token}")
            
            # Extraire payment_id depuis custom_data (c'est un tableau d'objets)
            payment_id = None
            transaction_id_custom = None
            
            if isinstance(custom_data, list):
                for item in custom_data:
                    if isinstance(item, dict):
                        keyof = item.get('keyof_customdata')
                        valueof = item.get('valueof_customdata')
                        
                        if keyof == 'payment_id':
                            payment_id = valueof
                        elif keyof == 'transaction_id':
                            transaction_id_custom = valueof
            
            logger.info(f"Extracted from custom_data - payment_id: {payment_id}, transaction_id: {transaction_id_custom}")
            
            # Chercher le paiement
            payment = None
            
            # 1. Chercher par payment_id (custom_data)
            if payment_id:
                try:
                    payment = Payment.objects.get(id=payment_id)
                    logger.info(f"✅ Paiement trouvé par payment_id: {payment.id}")
                except Payment.DoesNotExist:
                    logger.warning(f"⚠️ Paiement non trouvé avec payment_id: {payment_id}")
            
            # 2. Si pas trouvé, chercher par token
            if not payment and token:
                try:
                    payment = Payment.objects.get(transaction_token=token)
                    logger.info(f"✅ Paiement trouvé par token: {payment.id}")
                except Payment.DoesNotExist:
                    logger.warning(f"⚠️ Paiement non trouvé avec token: {token}")
                except Payment.MultipleObjectsReturned:
                    payment = Payment.objects.filter(transaction_token=token).first()
                    logger.warning(f"⚠️ Plusieurs paiements trouvés avec token, utilisation du premier: {payment.id}")
            
            # Si aucun paiement trouvé
            if not payment:
                logger.error("❌ Paiement non trouvé après toutes les tentatives")
                return Response({
                    "status": "error",
                    "message": "Paiement non trouvé"
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Éviter de traiter deux fois le même paiement
            if payment.status == 'completed':
                logger.info("Paiement déjà complété")
                return Response({
                    "status": "success",
                    "message": "Paiement déjà traité"
                }, status=status.HTTP_200_OK)
            
            # Mettre à jour le statut selon la doc LigdiCash
            old_status = payment.status
            
            # response_code: "00" = succès, "01" = erreur
            # status: "completed", "pending", "nocompleted"
            if response_code == "00" and transaction_status == "completed":
                payment.status = "completed"
                logger.info(f"✅ Paiement #{payment.id} marqué comme complété")
                
                # Mettre à jour le statut de la commande
                if payment.order:
                    payment.order.status = 'processing'
                    payment.order.save()
                    logger.info(f"Commande #{payment.order.id} mise à jour : pending → processing")
                    
            elif transaction_status == "nocompleted" or response_code == "01":
                payment.status = "failed"
                logger.info(f"❌ Paiement #{payment.id} marqué comme échoué")
                
                # Mettre à jour le statut de la commande
                if payment.order:
                    payment.order.status = 'cancelled'
                    payment.order.save()
                    logger.info(f"Commande #{payment.order.id} mise à jour : pending → cancelled")
                    
            elif transaction_status == "pending":
                payment.status = "processing"
                logger.info(f"⏳ Paiement #{payment.id} en attente")
            
            # Mettre à jour les autres champs avec les données du callback
            final_amount = amount or montant
            if final_amount:
                payment.amount = final_amount
            if token:
                payment.transaction_token = token
            if transaction_id_ligdicash:
                payment.transaction_id = transaction_id_ligdicash
            
            payment.save()
            
            logger.info(f"Paiement #{payment.id} mis à jour: {old_status} → {payment.status}")
            
            return Response({
                "status": "success",
                "payment_id": payment.id,
                "payment_status": payment.status,
                "message": "Callback traité avec succès"
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Erreur dans le callback: {str(e)}", exc_info=True)
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class VerifyPaymentView(APIView):
    """
    Valider un paiement avec le code OTP (pour paiements sans redirection)
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Valider un paiement avec OTP",
        description="Valide un paiement sans redirection en utilisant le code OTP reçu par SMS. Utilisez le MÊME numéro de téléphone que pour la demande d'OTP.",
        tags=['Payments'],
        request={
            'application/json': {
                'example': {
                    "amount": 5000,
                    "payment_method": "orange_bf_sans_redir",
                    "phone_number": "22670123456",
                    "otp": "123456",
                    "description": "Recharge compte"
                }
            }
        }
    )
    def post(self, request):
        try:
            user = request.user
            amount = request.data.get('amount')
            payment_method = request.data.get('payment_method')
            phone_number = request.data.get('phone_number')
            otp = request.data.get('otp')
            description = request.data.get('description', '')
            
            logger.info(f"=== DÉBUT VALIDATION OTP ===")
            logger.info(f"User: {user.id} ({user.email}), Method: {payment_method}, Phone: {phone_number}, Amount: {amount}, OTP: {otp[:3]}***")
            
            # Validation des données
            if not payment_method:
                return Response({
                    "detail": "payment_method est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if not phone_number:
                return Response({
                    "detail": "phone_number est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if not otp:
                return Response({
                    "detail": "otp est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if not amount:
                return Response({
                    "detail": "amount est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Vérifier que c'est bien un paiement sans redirection
            if '_sans_redir' not in payment_method:
                return Response({
                    "detail": "Cet endpoint est uniquement pour les paiements sans redirection"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                amount = float(amount)
                if amount <= 0:
                    return Response({
                        "detail": "Le montant doit être positif"
                    }, status=status.HTTP_400_BAD_REQUEST)
            except (ValueError, TypeError):
                return Response({
                    "detail": "Montant invalide"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Récupérer le paiement en attente ou en cours
            try:
                payment = Payment.objects.filter(
                    user=user,
                    order__isnull=True,
                    status__in=['pending', 'processing'],
                    payment_method=payment_method,
                    amount=amount
                ).last()
                
                if not payment:
                    # Essayer sans filtrer par montant (au cas où le montant a changé)
                    payment = Payment.objects.filter(
                        user=user,
                        order__isnull=True,
                        status__in=['pending', 'processing'],
                        payment_method=payment_method
                    ).last()
                    
                    if not payment:
                        logger.error(f"Aucun paiement en attente trouvé pour user={user.id}, method={payment_method}")
                        
                        # Debug: afficher tous les paiements de l'utilisateur
                        all_payments = Payment.objects.filter(user=user, order__isnull=True).order_by('-created_at')[:5]
                        logger.error(f"Paiements récents de l'utilisateur: {[(p.id, p.status, p.amount, p.payment_method) for p in all_payments]}")
                        
                        return Response({
                            "detail": "Paiement en attente non trouvé. Veuillez d'abord créer un paiement avec /api/payment/create/",
                            "info": "Assurez-vous d'avoir appelé /api/payment/create/ d'abord pour demander l'OTP",
                            "recent_payments": [{"id": p.id, "status": p.status, "amount": str(p.amount)} for p in all_payments]
                        }, status=status.HTTP_404_NOT_FOUND)
                    else:
                        # Paiement trouvé mais avec un montant différent
                        logger.warning(f"Paiement trouvé mais montant différent: {payment.amount} vs {amount}")
                        logger.info(f"Utilisation du paiement #{payment.id} avec montant {payment.amount}")
            except Exception as e:
                logger.error(f"Erreur lors de la récupération du paiement: {str(e)}")
                return Response({
                    "detail": f"Erreur lors de la récupération du paiement: {str(e)}"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # Récupérer les clés API
            api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
            api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
            
            if not api_key or not api_token:
                return Response({
                    "detail": "Configuration API manquante"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # En-têtes pour Ligdicash
            headers = {
                'Apikey': api_key,
                'Authorization': f'Bearer {api_token}',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
            
            # Préparer les items
            order_items = []
            order_items.append({
                "name": description or "Paiement",
                "description": description or f"Paiement de {amount} FCFA",
                "quantity": 1,
                "unit_price": int(amount),
                "total_price": int(amount)
            })
            
            # URLs de callback
            base_url = request.build_absolute_uri('/')[:-1]
            callback_url = f"{base_url}/api/payment/callback/"
            return_url = f"{base_url}/management/?payment=success"
            cancel_url = f"{base_url}/management/?payment=cancel"
            
            # Générer un ID de transaction pour la validation
            validation_transaction_id = str(uuid.uuid4())
            
            logger.info(f"Paiement trouvé: #{payment.id}, créé le {payment.created_at}")
            logger.info(f"Préparation de la requête de validation OTP vers LigdiCash")
            
            # Préparer les données pour la validation avec OTP (format LigdiCash)
            payment_description = description or "Paiement"
            payment_data = {
                "commande": {
                    "invoice": {
                        "items": order_items,
                        "total_amount": int(amount),
                        "devise": "XOF",
                        "description": payment_description,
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
                    "custom_data": [
                        {
                            "payment_id": str(payment.id)
                        },
                        {
                            "transaction_id": str(validation_transaction_id)
                        }
                    ]
                }
            }
            
            # Gestion différente selon l'opérateur
            if "orange" in payment_method.lower():
                # Orange Money - Validation avec /straight/checkout-invoice/create
                logger.info("=== VALIDATION OTP ORANGE MONEY VIA LIGDICASH ===")
                logger.info(f"🔍 Validation OTP: {otp[:3]}***")
                logger.info(f"📱 Numéro: {phone_number}")
                logger.info(f"💰 Montant: {amount}")
                
                # Vérifier que l'OTP est valide
                if not otp.isdigit() or len(otp) != 6:
                    logger.error(f"❌ OTP invalide: {otp}")
                    payment.status = 'failed'
                    payment.save()
                    
                    return Response({
                        "detail": "Code OTP invalide. L'OTP doit être un code à 6 chiffres.",
                        "response_code": "01",
                        "error_type": "invalid_otp"
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Appel à l'API LigdiCash pour valider l'OTP avec /straight/checkout-invoice/create
                validate_url = "https://app.ligdicash.com/pay/v01/straight/checkout-invoice/create"
                
                # Préparer les données pour la validation (selon la doc officielle)
                validation_data = {
                    "commande": {
                        "invoice": {
                            "items": order_items,
                            "total_amount": int(amount),
                            "devise": "XOF",
                            "description": payment_description,
                            "customer": phone_number,
                            "customer_firstname": user.first_name or "Client",
                            "customer_lastname": user.last_name or "Orange",
                            "customer_email": user.email or "client@orange.bf",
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
                        "custom_data": [
                            {
                                "payment_id": str(payment.id)
                            },
                            {
                                "transaction_id": str(validation_transaction_id)
                            }
                        ]
                    }
                }
                
                logger.info("=" * 80)
                logger.info("📤 VALIDATION OTP ORANGE MONEY VIA LIGDICASH")
                logger.info("=" * 80)
                logger.info(f"🔗 URL: {validate_url}")
                logger.info(f"📦 Données envoyées:")
                logger.info(json.dumps(validation_data, indent=2, ensure_ascii=False))
                
                validate_response = requests.post(
                    validate_url,
                    headers=headers,
                    json=validation_data
                )
                
                logger.info("=" * 80)
                logger.info("📥 RÉPONSE VALIDATION ORANGE MONEY")
                logger.info("=" * 80)
                logger.info(f"📊 Status HTTP: {validate_response.status_code}")
                logger.info(f"📝 Réponse complète:")
                try:
                    response_json = validate_response.json()
                    logger.info(json.dumps(response_json, indent=2, ensure_ascii=False))
                except:
                    logger.info(validate_response.text)
                logger.info("=" * 80)
                
                if validate_response.status_code == 200:
                    validate_data = validate_response.json()
                    
                    if validate_data.get('response_code') == '00':
                        # Succès - récupérer le token
                        token = validate_data.get('token')
                        
                        # Mettre à jour le paiement
                        payment.transaction_token = token
                        payment.status = 'completed'
                        payment.save()
                        
                        logger.info(f"✅ Paiement Orange Money validé avec succès - Token: {token}")
                        
                        return Response({
                            "success": True,
                            "message": "Paiement Orange Money validé avec succès",
                            "payment_id": payment.id,
                            "transaction_id": validation_transaction_id,
                            "token": token,
                            "phone_number": phone_number,
                            "amount": int(amount),
                            "operator": "Orange Money",
                            "status": "completed",
                            "info": "Paiement validé via LigdiCash - Orange Money sans redirection"
                        }, status=status.HTTP_200_OK)
                    else:
                        # Erreur validation
                        payment.status = 'failed'
                        payment.save()
                        
                        logger.error(f"❌ Erreur validation Orange: {validate_data}")
                        
                        return Response({
                            "detail": f"Erreur lors de la validation Orange Money: {validate_data.get('response_text', 'Erreur inconnue')}",
                            "response_code": validate_data.get('response_code'),
                            "orange_response": validate_data
                        }, status=status.HTTP_400_BAD_REQUEST)
                else:
                    payment.status = 'failed'
                    payment.save()
                    
                    logger.error(f"❌ Erreur HTTP validation Orange: {validate_response.status_code} - {validate_response.text}")
                    
                    return Response({
                        "detail": "Erreur lors de la validation Orange Money",
                        "status_code": validate_response.status_code,
                        "response": validate_response.text[:200]
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
            elif "moov" in payment_method.lower():
                # Moov Money - Validation avec confirmation
                logger.info("=== VALIDATION MOOV MONEY ===")
                logger.info(f"🔍 Validation confirmation: {otp}")
                
                if otp.lower() not in ['approved', 'confirmed', 'ok']:
                    logger.error(f"❌ Confirmation Moov invalide: {otp}")
                    payment.status = 'failed'
                    payment.save()
                    
                    return Response({
                        "detail": "Confirmation invalide. Utilisez 'approved', 'confirmed' ou 'ok' pour Moov Money.",
                        "response_code": "01",
                        "error_type": "invalid_confirmation"
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Marquer le paiement comme validé
                payment.status = 'completed'
                payment.save()
                
                return Response({
                    "success": True,
                    "message": "Paiement Moov Money validé avec succès",
                    "payment_id": payment.id,
                    "transaction_id": validation_transaction_id,
                    "phone_number": phone_number,
                    "amount": int(amount),
                    "operator": "Moov Money",
                    "status": "completed",
                    "info": "Paiement validé - Moov Money sans redirection"
                }, status=status.HTTP_200_OK)
            
            else:
                # Autres opérateurs - Appel API LigdiCash
                logger.info("=== VALIDATION AUTRE OPÉRATEUR (API LIGDICASH) ===")
                
                # Appel à l'API pour valider avec OTP
                validate_url = "https://app.ligdicash.com/pay/v02/debitwallet/withotp"
                
                logger.info("=" * 80)
                logger.info("📤 ENVOI VALIDATION OTP À LIGDICASH")
                logger.info("=" * 80)
                logger.info(f"🔗 URL: {validate_url}")
                logger.info(f"🔑 Headers:")
                logger.info(f"   - Apikey: {api_key[:10]}...{api_key[-5:]}")
                logger.info(f"   - Authorization: Bearer {api_token[:20]}...{api_token[-10:]}")
                logger.info(f"   - Accept: application/json")
                logger.info(f"   - Content-Type: application/json")
                logger.info(f"📦 Données envoyées:")
                logger.info(json.dumps(payment_data, indent=2, ensure_ascii=False))
                
                validate_response = requests.post(
                    validate_url,
                    headers=headers,
                    json=payment_data
                )
                
                logger.info("=" * 80)
                logger.info("📥 RÉPONSE DE LIGDICASH")
                logger.info("=" * 80)
                logger.info(f"📊 Status HTTP: {validate_response.status_code}")
                logger.info(f"📄 Headers de réponse: {dict(validate_response.headers)}")
                logger.info(f"📝 Body complet:")
                try:
                    response_json = validate_response.json()
                    logger.info(json.dumps(response_json, indent=2, ensure_ascii=False))
                except:
                    logger.info(validate_response.text)
                logger.info("=" * 80)
            
            # Continuer seulement pour les autres opérateurs
            if "orange" not in payment_method.lower() and "moov" not in payment_method.lower():
                if validate_response.status_code == 200:
                    validate_data = validate_response.json()
                    logger.info(f"Données validation: {validate_data}")
                    
                    if validate_data.get('response_code') == '00':
                        # Transaction créée, maintenant vérifier le statut
                        token = validate_data.get('token')
                    
                    # Vérifier le statut de la transaction
                    verify_url = f"https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/confirm/?invoiceToken={token}"
                    
                    # Headers pour la vérification (selon doc LigdiCash, c'est POST avec data vide)
                    verify_headers = {
                        'Apikey': api_key,
                        'Authorization': f'Bearer {api_token}',
                        'Accept': 'application/json',
                        'Content-Type': 'application/json'
                    }
                    
                    logger.info("=" * 80)
                    logger.info("🔍 VÉRIFICATION DU STATUT AUPRÈS DE LIGDICASH (Tentative 1)")
                    logger.info("=" * 80)
                    logger.info(f"🔗 URL: {verify_url}")
                    logger.info(f"🔑 Méthode: GET")
                    
                    # Première tentative (GET car POST donne erreur 405)
                    verify_response = requests.get(verify_url, headers=verify_headers)
                    
                    logger.info(f"📊 Status HTTP: {verify_response.status_code}")
                    logger.info(f"📝 Réponse complète:")
                    try:
                        verify_json = verify_response.json()
                        logger.info(json.dumps(verify_json, indent=2, ensure_ascii=False))
                    except:
                        logger.info(verify_response.text)
                    logger.info("=" * 80)
                    
                    if verify_response.status_code == 200:
                        verify_data = verify_response.json()
                        logger.info(f"Données vérification: {verify_data}")
                        
                        # Si le statut est "pending", attendre 3 secondes et réessayer
                        if verify_data.get('response_code') == '00' and verify_data.get('status') == 'pending':
                            logger.info("⏳ Statut 'pending', attente de 3 secondes avant nouvelle vérification...")
                            time.sleep(3)
                            
                            logger.info("=" * 80)
                            logger.info("🔍 VÉRIFICATION DU STATUT AUPRÈS DE LIGDICASH (Tentative 2)")
                            logger.info("=" * 80)
                            
                            # Deuxième tentative
                            verify_response = requests.get(verify_url, headers=verify_headers)
                            
                            logger.info(f"📊 Status HTTP: {verify_response.status_code}")
                            logger.info(f"📝 Réponse complète:")
                            try:
                                verify_json = verify_response.json()
                                logger.info(json.dumps(verify_json, indent=2, ensure_ascii=False))
                            except:
                                logger.info(verify_response.text)
                            logger.info("=" * 80)
                            
                            if verify_response.status_code == 200:
                                verify_data = verify_response.json()
                                logger.info(f"Données vérification (tentative 2): {verify_data}")
                        
                        # Vérifier que le paiement est vraiment complété
                        if verify_data.get('response_code') == '00' and verify_data.get('status') == 'completed':
                            # Paiement réussi
                            transaction_id = verify_data.get('transaction_id', str(uuid.uuid4()))
                            
                            # Mettre à jour le paiement
                            payment.status = 'completed'
                            payment.transaction_id = transaction_id
                            payment.transaction_token = token
                            payment.save()
                            
                            # Créer une transaction
                            transaction_description = f"Paiement sans redirection - {description or 'Paiement'}"
                            transaction = Transaction.objects.create(
                                transaction_id=transaction_id,
                                user=user,
                                amount=amount,
                                operator=verify_data.get('operator_name', 'LigdiCash'),
                                phone_number=phone_number,
                                status="completed",
                                ligdicash_token=token,
                                response_code="00",
                                description=transaction_description
                            )
                            
                            return Response({
                                "success": True,
                                "message": "Paiement effectué avec succès",
                                "payment_id": payment.id,
                                "transaction_id": transaction.transaction_id,
                                "token": token,
                                "operator": verify_data.get('operator_name'),
                                "amount": verify_data.get('amount')
                            }, status=status.HTTP_200_OK)
                        else:
                            # Si le statut est toujours "pending" après 2 tentatives
                            if verify_data.get('response_code') == '00' and verify_data.get('status') == 'pending':
                                # Le paiement est en cours de traitement
                                transaction_id = verify_data.get('transaction_id', str(uuid.uuid4()))
                                
                                payment.status = 'processing'
                                payment.transaction_id = transaction_id
                                payment.transaction_token = token
                                payment.save()
                                
                                # Créer une transaction avec statut "pending"
                                transaction_description = f"Paiement sans redirection - {description or 'Paiement'}"
                                transaction = Transaction.objects.create(
                                    transaction_id=transaction_id,
                                    user=user,
                                    amount=amount,
                                    operator=verify_data.get('operator_name', 'LigdiCash'),
                                    phone_number=phone_number,
                                    status="pending",
                                    ligdicash_token=token,
                                    response_code="00",
                                    description=transaction_description
                                )
                                
                                return Response({
                                    "success": True,
                                    "message": "Paiement en cours de traitement",
                                    "payment_id": payment.id,
                                    "transaction_id": transaction.transaction_id,
                                    "token": token,
                                    "status": "processing",
                                    "info": "Le paiement est en cours. Vérifiez le statut dans quelques minutes avec /api/payment/status/",
                                    "operator": verify_data.get('operator_name'),
                                    "amount": verify_data.get('amount')
                                }, status=status.HTTP_202_ACCEPTED)
                            else:
                                # Paiement échoué
                                payment.status = 'failed'
                                payment.save()
                                
                                return Response({
                                    "detail": f"Paiement non complété. Statut: {verify_data.get('status')}",
                                    "status": verify_data.get('status'),
                                    "response_code": verify_data.get('response_code')
                                }, status=status.HTTP_400_BAD_REQUEST)
                    else:
                        # Erreur lors de la vérification
                        payment.status = 'failed'
                        payment.save()
                        
                        logger.error(f"Erreur vérification - Status: {verify_response.status_code}, Body: {verify_response.text}")
                        
                        return Response({
                            "detail": "Erreur lors de la vérification du paiement",
                            "http_status": verify_response.status_code,
                            "ligdicash_response": verify_response.text[:500]
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                else:
                    # Paiement échoué
                    payment.status = 'failed'
                    payment.save()
                    
                    return Response({
                        "detail": validate_data.get('response_text', 'Erreur lors du paiement'),
                        "response_code": validate_data.get('response_code')
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                payment.status = 'failed'
                payment.save()
                
                return Response({
                    "detail": "Erreur lors de la validation du paiement"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except Exception as e:
            error_details = traceback.format_exc()
            logger.error(f"Erreur lors de la validation OTP: {str(e)}\n{error_details}", exc_info=True)
            return Response({
                "detail": f"Erreur: {str(e)}",
                "error_type": type(e).__name__,
                "traceback": error_details
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CheckPaymentStatusView(APIView):
    """
    Vérifier le statut d'un paiement existant (pour paiements avec redirection)
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Vérifier le statut d'un paiement",
        description="Vérifie le statut d'un paiement en utilisant le token LigdiCash (surtout pour les paiements avec redirection)",
        tags=['Payments']
    )
    def post(self, request):
        try:
            payment_id = request.data.get('payment_id')
            
            if not payment_id:
                return Response({
                    "detail": "payment_id est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Récupérer le paiement
            try:
                payment = Payment.objects.get(id=payment_id, user=request.user)
            except Payment.DoesNotExist:
                return Response({
                    "detail": "Paiement non trouvé"
                }, status=status.HTTP_404_NOT_FOUND)
            
            if not payment.transaction_token:
                return Response({
                    "detail": "Token de transaction manquant"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Récupérer les clés API
            api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
            api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
            
            if not api_key or not api_token:
                return Response({
                    "detail": "Configuration API manquante"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            # En-têtes pour Ligdicash
            headers = {
                'Apikey': api_key,
                'Authorization': f'Bearer {api_token}',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
            
            # Appel à l'API pour vérifier le statut
            verify_url = f"https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/confirm/?invoiceToken={payment.transaction_token}"
            
            logger.info(f"Vérification du statut avec GET: {verify_url}")
            verify_response = requests.get(verify_url, headers=headers)
            
            if verify_response.status_code == 200:
                verify_data = verify_response.json()
                
                # Mettre à jour le statut si nécessaire
                if verify_data.get('response_code') == '00' and verify_data.get('status') == 'completed':
                    if payment.status != 'completed':
                        payment.status = 'completed'
                        payment.save()
                
                return Response({
                    "success": True,
                    "payment_id": payment.id,
                    "status": payment.status,
                    "transaction_status": verify_data.get('status'),
                    "response_code": verify_data.get('response_code'),
                    "amount": verify_data.get('amount'),
                    "operator": verify_data.get('operator_name'),
                    "customer": verify_data.get('customer')
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    "detail": "Erreur lors de la vérification"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except Exception as e:
            logger.error(f"Erreur lors de la vérification: {str(e)}", exc_info=True)
            return Response({
                "detail": f"Erreur: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

