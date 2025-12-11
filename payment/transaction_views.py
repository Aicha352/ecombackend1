import json
import requests
import uuid
import logging
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Q
from datetime import datetime
from .models import Transaction
from .serializers import TransactionSerializer

logger = logging.getLogger(__name__)

class CreateTransactionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user = request.user
            logger.info(f"Création de la transaction pour l'utilisateur: {user.id}")

            # Vérifier si l'utilisateur est actif
            if not user.is_active:
                logger.error(f"Utilisateur {user.id} inactif.")
                return Response(
                    {"detail": "Utilisateur inactif."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Données de la requête
            amount = request.data.get("amount")
            description = request.data.get("description", "Achat de produits")
            phone_number = request.data.get("phone_number", user.email)  # Utiliser l'email comme fallback
            logger.info(f"Montant demandé: {amount}, Description: {description}")

            # Validation du montant
            if not amount or not str(amount).replace('.', '', 1).isdigit():
                logger.error(f"Montant invalide: {amount}")
                return Response(
                    {"detail": "Montant invalide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            amount = float(amount)

            # Générer un ID unique pour la transaction
            transaction_id = str(uuid.uuid4())  
            logger.info(f"ID unique de la transaction généré: {transaction_id}")

            # URL dynamique pour le callback
            callback_url = request.build_absolute_uri(f"/api/transaction/callback/")
            return_url = getattr(settings, 'LIGDICASH_RETURN_URL', "https://client.ligdicash.com/return_url")
            cancel_url = getattr(settings, 'LIGDICASH_CANCEL_URL', "https://votresite.com/cancel")

            # Récupérer les clés API depuis les variables d'environnement
            api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
            api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
            
            if not api_key or not api_token:
                logger.error("Clés API Ligdicash non configurées")
                return Response(
                    {"detail": "Configuration API manquante."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # En-têtes pour Ligdicash
            headers = {
                'Apikey': api_key,
                'Authorization': f'Bearer {api_token}',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }

            data = {
                "commande": {
                    "invoice": {
                        "items": [
                            {
                                "name": "Produit",
                                "description": description,
                                "quantity": 1,
                                "unit_price": amount,
                                "total_price": amount
                            }
                        ],
                        "total_amount": amount,
                        "devise": "XOF",
                        "description": description,
                        "customer": "",
                        "customer_firstname": getattr(user, 'first_name', ''),
                        "customer_lastname": getattr(user, 'last_name', ''),
                        "customer_email": user.email,
                        "external_id": transaction_id,
                        "otp": ""
                    },
                    "store": {
                        "name": getattr(settings, 'LIGDICASH_SERVICE_NAME', 'E-Commerce Store'),
                        "website_url": getattr(settings, 'LIGDICASH_WEBSITE_URL', 'https://votresite.com')
                    },
                    "actions": {
                        "cancel_url": cancel_url,
                        "return_url": return_url,
                        "callback_url": callback_url
                    },
                    "custom_data": [
                        {
                            "user_id": str(user.id)
                        },
                        {
                            "transaction_id": transaction_id
                        }
                    ]
                }
            }

            # Appel à l'API Ligdicash
            response = requests.post(
                'https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/create',
                headers=headers,
                data=json.dumps(data)
            )
            logger.info(f"Réponse API Ligdicash: {response.status_code}, {response.text}")

            if response.status_code == 200:
                response_data = response.json()
                transaction_url = response_data.get("response_text")  # URL de paiement

                if transaction_url:
                    # Sauvegarde de la transaction dans la base de données
                    transaction = Transaction.objects.create(
                        transaction_id=transaction_id,
                        user=user,
                        amount=amount,
                        phone_number=phone_number,
                        status="pending",
                        transaction_url=transaction_url,
                        response_code=response_data.get("response_code"),
                        description=description
                    )

                    return Response({
                        "transaction_id": str(transaction.transaction_id),
                        "amount": float(transaction.amount),
                        "transaction_url": transaction.transaction_url,
                        "message": "Transaction créée avec succès.",
                        "token": response_data.get("token"),  # Token si nécessaire
                        "phone": transaction.phone_number,
                        "firstname": getattr(user, 'first_name', ''),
                        "lastname": getattr(user, 'last_name', ''),
                        "date": transaction.date,
                    }, status=status.HTTP_201_CREATED)
                else:
                    logger.error("Le lien de paiement n'a pas été généré par Ligdicash.")
                    return Response({
                        "status": "error",
                        "message": "Le lien de paiement n'a pas été généré par Ligdicash."
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            else:
                logger.error(f"Erreur API Ligdicash: {response.text}")
                return Response({
                    "status": "error",
                    "message": "Échec de la création de la transaction.",
                    "details": response.text
                }, status=response.status_code)

        except Exception as e:
            logger.error(f"Erreur lors de la création de la transaction: {str(e)}")
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
class CallbackTransactionView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, source=None):  # source est optionnel
        print(f"Callback reçu, source: {source}")

        try:
            custom_data = request.data.get("custom_data", {})
            transaction_id = custom_data.get("transaction_id")
            amount = request.data.get("amount")
            response_code = request.data.get("response_code")
            status_callback = request.data.get("status")  
            customer_data = request.data.get("customer", {})
            operator_name = request.data.get("operator_name", "Ligdicash")

            customer_firstname = customer_data.get("firstname")
            customer_lastname = customer_data.get("lastname")
            customer_email = customer_data.get("email")
            customer_phone = customer_data.get("phone")

            if not transaction_id:
                return Response({
                    "status": "error",
                    "message": "transaction_id manquant"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Trouver la transaction existante
            try:
                transaction = Transaction.objects.get(transaction_id=transaction_id)
            except Transaction.DoesNotExist:
                return Response({
                    "status": "error",
                    "message": "Transaction non trouvée"
                }, status=status.HTTP_404_NOT_FOUND)

            # Mise à jour du statut
            if response_code == "00" and status_callback == "completed":
                transaction.status = "completed"
            elif response_code in ["01", "02"] or status_callback == "failed":
                transaction.status = "failed"

            # Mise à jour des champs
            transaction.amount = amount
            transaction.phone_number = customer_phone
            transaction.operator = operator_name
            transaction.response_code = response_code
            if source:
                transaction.source = source

            transaction.save()

            print(f"Transaction {transaction.transaction_id} mise à jour - Statut: {transaction.status}, Source: {transaction.source}")

            return Response({
                "status": "success",
                "transaction_id": str(transaction.transaction_id),
                "status": transaction.status,
                "source": transaction.source,
                "message": f"Transaction mise à jour avec succès."
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(f"Erreur callback: {str(e)}")
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GetTransactionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user = request.user
            start_date = request.GET.get("start_date")
            end_date = request.GET.get("end_date")
            status_filter = request.GET.get("status")

            filter_query = Q(user=user)

            if start_date:
                try:
                    start_date_obj = datetime.strptime(start_date, "%Y-%m-%d")
                    filter_query &= Q(date__date__gte=start_date_obj)
                except ValueError:
                    return Response(
                        {"error": "Format de start_date invalide. Utilisez YYYY-MM-DD."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            if end_date:
                try:
                    end_date_obj = datetime.strptime(end_date, "%Y-%m-%d")
                    end_date_obj = end_date_obj.replace(hour=23, minute=59, second=59)
                    filter_query &= Q(date__lte=end_date_obj)
                except ValueError:
                    return Response(
                        {"error": "Format de end_date invalide. Utilisez YYYY-MM-DD."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            if status_filter:
                filter_query &= Q(status=status_filter)

            transactions = Transaction.objects.filter(filter_query).order_by('-date')
            
            if not transactions.exists():
                return Response(
                    {"message": "Aucune transaction trouvée."},
                    status=status.HTTP_404_NOT_FOUND
                )

            serializer = TransactionSerializer(transactions, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"status": "error", "message": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CheckoutCartView(APIView):
    """Vue pour gérer le paiement du panier avec LigdiCash"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user = request.user
            cart_items = request.data.get('cart_items', [])
            customer_info = request.data.get('customer_info', {})
            
            logger.info(f"Checkout du panier pour l'utilisateur: {user.id}")

            # Validation du panier
            if not cart_items or len(cart_items) == 0:
                return Response(
                    {"detail": "Le panier est vide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Calculer le montant total et préparer les articles pour LigdiCash
            total_amount = 0
            ligdicash_items = []
            items_summary = []  # Pour la description détaillée
            
            for item in cart_items:
                product_id = item.get('product_id')
                product_name = item.get('product_name', 'Produit')
                product_description = item.get('product_description', '')
                product_brand = item.get('product_brand', '')
                product_category = item.get('product_category', '')
                quantity = int(item.get('quantity', 1))
                unit_price = float(item.get('unit_price', 0))
                total_price = quantity * unit_price
                
                total_amount += total_price
                
                # Description enrichie pour LigdiCash
                full_description = product_description
                if not full_description:
                    full_description = f"{product_name}"
                    if product_brand:
                        full_description += f" - {product_brand}"
                    if product_category:
                        full_description += f" ({product_category})"
                
                ligdicash_items.append({
                    "name": product_name,
                    "description": full_description[:255],  # Limiter à 255 caractères
                    "quantity": quantity,
                    "unit_price": int(unit_price),  # Ligdicash attend des entiers en XOF
                    "total_price": int(total_price)
                })
                
                # Résumé pour la description générale
                items_summary.append(f"{quantity}x {product_name}")

            # Convertir en XOF (arrondir à l'entier)
            total_amount_xof = int(total_amount)
            
            logger.info(f"Montant total: {total_amount_xof} XOF")

            # Générer un UUID pour la transaction
            transaction_uuid = uuid.uuid4()
            # Générer un ID externe pour LigdiCash
            external_transaction_id = f"TXN-{transaction_uuid}"
            logger.info(f"ID de transaction généré: {external_transaction_id}")

            # URLs de callback
            base_url = request.build_absolute_uri('/')[:-1]  # Enlever le slash final
            callback_url = f"{base_url}/api/transaction/ligdicash/callback/"
            return_url = f"{base_url}/management/?payment=success"
            cancel_url = f"{base_url}/management/?payment=cancel"

            # Récupérer les clés API
            api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
            api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
            
            if not api_key or not api_token:
                logger.error("Clés API Ligdicash non configurées")
                return Response(
                    {"detail": "Configuration API manquante. Veuillez contacter l'administrateur."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # En-têtes pour Ligdicash
            headers = {
                'Apikey': api_key,
                'Authorization': f'Bearer {api_token}',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }

            # Créer une description détaillée de la commande
            invoice_description = f"Achat de {len(cart_items)} article(s): {', '.join(items_summary[:3])}"
            if len(items_summary) > 3:
                invoice_description += f" et {len(items_summary) - 3} autre(s)"
            
            # Données pour Ligdicash
            ligdicash_data = {
                "commande": {
                    "invoice": {
                        "items": ligdicash_items,
                        "total_amount": total_amount_xof,
                        "devise": "XOF",
                        "description": invoice_description[:255],  # Limiter à 255 caractères
                        "customer": "",  # Toujours vide - LigdiCash demande le numéro sur leur page
                        "customer_firstname": user.first_name or customer_info.get('firstname', user.email.split('@')[0]),
                        "customer_lastname": user.last_name or customer_info.get('lastname', ''),
                        "customer_email": user.email,
                        "external_id": "",  # Toujours vide selon la doc
                        "otp": ""  # Toujours vide selon la doc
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
                            "transaction_id": str(transaction_uuid)
                        }
                    ]
                }
            }

            # Appel à l'API Ligdicash
            print("\n" + "=" * 80)
            print("🚀 CRÉATION DE TRANSACTION LIGDICASH")
            print("=" * 80)
            print(f"👤 Utilisateur: {user.email}")
            print(f"💰 Montant total: {total_amount_xof} XOF")
            print(f"📦 Nombre d'articles: {len(cart_items)}")
            print(f"🔑 API Key: {api_key[:15]}...")
            print(f"🔐 API Token: {api_token[:30]}...")
            print("\n📤 Données envoyées à LigdiCash:")
            print(json.dumps(ligdicash_data, indent=2, ensure_ascii=False))
            print("=" * 80)
            
            logger.info(f"Création transaction - User: {user.email}, Amount: {total_amount_xof} XOF")
            
            response = requests.post(
                'https://app.ligdicash.com/pay/v01/redirect/checkout-invoice/create',
                headers=headers,
                json=ligdicash_data,
                timeout=30
            )
            
            print("\n" + "=" * 80)
            print("📥 RÉPONSE DE LIGDICASH")
            print("=" * 80)
            print(f"📊 Status Code: {response.status_code}")
            print(f"📄 Réponse complète:")
            print(response.text)
            print("=" * 80 + "\n")
            
            logger.info(f"Réponse LigdiCash - Status: {response.status_code}, Body: {response.text}")

            if response.status_code == 200:
                response_data = response.json()
                response_code = response_data.get("response_code")
                
                if response_code == "00":
                    payment_url = response_data.get("response_text")
                    token = response_data.get("token")
                    
                    if payment_url:
                        # Créer une description détaillée pour la base de données
                        transaction_description = f"Commande: {', '.join(items_summary[:5])}"
                        if len(items_summary) > 5:
                            transaction_description += f" et {len(items_summary) - 5} autre(s)"
                        transaction_description += f" | Total: {total_amount_xof} XOF | Ref: {external_transaction_id}"
                        
                        # Sauvegarde de la transaction avec toutes les informations
                        transaction = Transaction.objects.create(
                            transaction_id=transaction_uuid,
                            user=user,
                            amount=total_amount,
                            phone_number=user.phone_number or "Non renseigné",  # Sera demandé par LigdiCash
                            status="pending",
                            transaction_url=payment_url,
                            ligdicash_token=token,  # Stocker le token LigdiCash
                            response_code=response_code,
                            description=transaction_description[:500],
                            source="ligdicash_payin",
                            items_data=cart_items  # Stocker les articles en JSON
                        )
                        
                        print("\n" + "🎉" * 40)
                        print("✅ TRANSACTION CRÉÉE AVEC SUCCÈS !")
                        print("🎉" * 40)
                        print(f"🆔 Transaction ID: {transaction.transaction_id}")
                        print(f"💰 Montant: {transaction.amount} FCFA")
                        print(f"👤 Utilisateur: {user.email}")
                        if user.first_name:
                            print(f"👤 Nom: {user.first_name} {user.last_name or ''}")
                        if user.phone_number:
                            print(f"📱 Téléphone: {user.phone_number}")
                        print(f"📊 Statut: {transaction.status}")
                        print(f"🔗 URL de paiement LigdiCash:")
                        print(f"   {payment_url}")
                        print(f"🎫 Token LigdiCash: {token}")
                        print(f"📝 Description: {transaction.description}")
                        print("=" * 80 + "\n")
                        
                        logger.info(f"✅ Transaction créée: {transaction.transaction_id}")
                        logger.info(f"✅ URL: {payment_url}")

                        return Response({
                            "success": True,
                            "transaction_id": str(transaction.transaction_id),
                            "amount": float(transaction.amount),
                            "payment_url": payment_url,
                            "token": token,
                            "message": "Transaction créée avec succès. Vous allez être redirigé vers la page de paiement."
                        }, status=status.HTTP_201_CREATED)
                    else:
                        print("\n❌ ERREUR - URL de paiement manquante")
                        print(f"Response: {json.dumps(response_data, indent=2, ensure_ascii=False)}\n")
                        logger.error("URL de paiement manquante dans la réponse Ligdicash")
                        return Response({
                            "success": False,
                            "message": "Le lien de paiement n'a pas été généré."
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                else:
                    error_message = response_data.get("response_text", "Erreur inconnue")
                    wiki_url = response_data.get("wiki", "")
                    
                    print("\n❌ ERREUR LIGDICASH")
                    print("=" * 80)
                    print(f"⚠️  Code de réponse: {response_code}")
                    print(f"⚠️  Message d'erreur: {error_message}")
                    print(f"📚 Wiki: {wiki_url}")
                    print(f"📄 Réponse complète:")
                    print(json.dumps(response_data, indent=2, ensure_ascii=False))
                    print("=" * 80 + "\n")
                    
                    logger.error(f"Erreur Ligdicash: {error_message}")
                    return Response({
                        "success": False,
                        "message": f"Erreur Ligdicash: {error_message}",
                        "wiki": wiki_url
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                print("\n❌ ERREUR HTTP")
                print("=" * 80)
                print(f"Status Code: {response.status_code}")
                print(f"Response: {response.text}")
                print("=" * 80 + "\n")
                
                logger.error(f"Erreur HTTP Ligdicash: {response.text}")
                return Response({
                    "success": False,
                    "message": "Échec de la création de la transaction.",
                    "details": response.text
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except requests.exceptions.Timeout:
            print("\n⏱️  TIMEOUT - Délai d'attente dépassé")
            print("=" * 80)
            print("La requête à LigdiCash a pris trop de temps")
            print("Vérifiez votre connexion Internet")
            print("=" * 80 + "\n")
            
            logger.error("Timeout lors de l'appel à Ligdicash")
            return Response({
                "success": False,
                "message": "Délai d'attente dépassé. Veuillez réessayer."
            }, status=status.HTTP_504_GATEWAY_TIMEOUT)
        
        except Exception as e:
            print("\n💥 ERREUR INATTENDUE")
            print("=" * 80)
            print(f"Type d'erreur: {type(e).__name__}")
            print(f"Message: {str(e)}")
            print("=" * 80 + "\n")
            
            logger.error(f"Erreur lors du checkout: {str(e)}", exc_info=True)
            return Response({
                "success": False,
                "message": f"Erreur: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VerifyTransactionView(APIView):
    """Vérifier le statut d'une transaction spécifique"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, transaction_id):
        try:
            user = request.user
            
            # Récupérer la transaction
            transaction = Transaction.objects.filter(
                transaction_id=transaction_id,
                user=user
            ).first()
            
            if not transaction:
                return Response({
                    "success": False,
                    "message": "Transaction non trouvée"
                }, status=status.HTTP_404_NOT_FOUND)
            
            serializer = TransactionSerializer(transaction)
            return Response({
                "success": True,
                "transaction": serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Erreur lors de la vérification: {str(e)}", exc_info=True)
            return Response({
                "success": False,
                "message": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class LigdicashCallbackView(APIView):
    """Endpoint de callback pour recevoir les notifications de LigdiCash"""
    permission_classes = [AllowAny]

    def post(self, request):
        logger.info("===== Callback LigdiCash reçu =====")
        logger.info(f"Data complète: {json.dumps(request.data, indent=2, ensure_ascii=False)}")
        
        try:
            data = request.data
            
            # Extraire les informations selon la doc LigdiCash
            response_code = data.get("response_code")  # "00" ou "01"
            token = data.get("token")  # Identifiant unique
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
            
            # Extraire transaction_id depuis custom_data (c'est un tableau d'objets)
            transaction_id_str = None
            user_id_str = None
            
            if isinstance(custom_data, list):
                for item in custom_data:
                    if isinstance(item, dict):
                        keyof = item.get('keyof_customdata')
                        valueof = item.get('valueof_customdata')
                        
                        if keyof == 'transaction_id':
                            transaction_id_str = valueof
                        elif keyof == 'user_id':
                            user_id_str = valueof
            
            print("\n" + "=" * 80)
            print("📞 CALLBACK LIGDICASH REÇU")
            print("=" * 80)
            print(f"🆔 Transaction ID (custom): {transaction_id_str}")
            print(f"🆔 Transaction ID (LigdiCash): {transaction_id_ligdicash}")
            print(f"📊 Statut: {transaction_status}")
            print(f"🔢 Response Code: {response_code}")
            print(f"💰 Montant: {amount or montant}")
            print(f"📱 Opérateur: {operator_name}")
            print(f"📞 Client: {customer}")
            print(f"🎫 Token: {token}")
            print("=" * 80 + "\n")
            
            logger.info(f"Extracted from custom_data - transaction_id: {transaction_id_str}, user_id: {user_id_str}")

            if not transaction_id_str:
                logger.error("transaction_id manquant dans le callback")
                return Response({
                    "status": "error",
                    "message": "transaction_id manquant"
                }, status=status.HTTP_400_BAD_REQUEST)

            # Chercher la transaction
            transaction = None
            
            # 1. Chercher par transaction_id (custom_data)
            if transaction_id_str:
                try:
                    transaction = Transaction.objects.get(transaction_id=transaction_id_str)
                    logger.info(f"✅ Transaction trouvée par transaction_id: {transaction.id}")
                except Transaction.DoesNotExist:
                    logger.warning(f"⚠️ Transaction non trouvée avec transaction_id: {transaction_id_str}")
            
            # 2. Si pas trouvé, chercher par token
            if not transaction and token:
                try:
                    transaction = Transaction.objects.get(ligdicash_token=token)
                    logger.info(f"✅ Transaction trouvée par token: {transaction.id}")
                except Transaction.DoesNotExist:
                    logger.warning(f"⚠️ Transaction non trouvée avec token: {token}")
            
            # Si aucune transaction trouvée
            if not transaction:
                logger.error("❌ Transaction non trouvée après toutes les tentatives")
                return Response({
                    "status": "error",
                    "message": "Transaction non trouvée"
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Éviter de traiter deux fois la même transaction
            if transaction.status == "completed":
                logger.info("Transaction déjà complétée, ignorée")
                return Response({
                    "status": "success",
                    "message": "Transaction déjà traitée"
                }, status=status.HTTP_200_OK)
            
            # Mise à jour du statut selon la doc LigdiCash
            old_status = transaction.status
            
            # response_code: "00" = succès, "01" = erreur
            # status: "completed", "pending", "nocompleted"
            if response_code == "00" and transaction_status == "completed":
                transaction.status = "completed"
                print("✅ Transaction marquée comme COMPLÉTÉE")
                logger.info("✅ Transaction marquée comme complétée")
                
            elif transaction_status == "nocompleted" or response_code == "01":
                transaction.status = "failed"
                print("❌ Transaction marquée comme ÉCHOUÉE")
                logger.info("❌ Transaction marquée comme échouée")
                
            elif transaction_status == "pending":
                transaction.status = "pending"
                print("⏳ Transaction reste en ATTENTE")
                logger.info("⏳ Transaction reste en attente")

            # Mise à jour des autres champs avec les données du callback
            final_amount = amount or montant
            if final_amount:
                transaction.amount = final_amount
            if customer:
                transaction.phone_number = customer
            if operator_name:
                transaction.operator = operator_name
            if response_code:
                transaction.response_code = response_code
            if token:
                transaction.ligdicash_token = token
            
            transaction.save()
            
            print("\n" + "🎊" * 40)
            print("✅ TRANSACTION MISE À JOUR")
            print("🎊" * 40)
            print(f"🆔 ID: {transaction.transaction_id}")
            print(f"📊 Statut: {old_status} → {transaction.status}")
            print(f"💰 Montant: {transaction.amount} FCFA")
            print(f"📱 Opérateur: {transaction.operator}")
            print(f"📞 Téléphone: {transaction.phone_number}")
            print("=" * 80 + "\n")
            
            logger.info(f"Transaction mise à jour: {transaction.transaction_id} - {transaction.status}")

            return Response({
                "status": "success",
                "transaction_id": str(transaction.transaction_id),
                "transaction_status": transaction.status,
                "message": "Callback traité avec succès"
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Erreur dans le callback: {str(e)}", exc_info=True)
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

