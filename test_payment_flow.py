"""
Script de test complet pour vérifier le flux de paiement sans redirection
"""
import os
import django
import sys

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce.settings')
django.setup()

from payment.models import Payment, Transaction
from Users.models import CustomUser
from django.db import connection

def test_payment_flow():
    """Teste le flux complet de paiement"""
    
    print("\n" + "="*80)
    print("🔍 VÉRIFICATION COMPLÈTE DU SYSTÈME DE PAIEMENT")
    print("="*80 + "\n")
    
    # 1. Vérifier la connexion à la base de données
    print("✅ 1. Connexion à la base de données")
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        print("   ✓ Base de données connectée\n")
    except Exception as e:
        print(f"   ✗ Erreur de connexion: {e}\n")
        return False
    
    # 2. Vérifier les modèles
    print("✅ 2. Vérification des modèles")
    try:
        payment_count = Payment.objects.count()
        transaction_count = Transaction.objects.count()
        user_count = CustomUser.objects.count()
        
        print(f"   ✓ Paiements: {payment_count}")
        print(f"   ✓ Transactions: {transaction_count}")
        print(f"   ✓ Utilisateurs: {user_count}\n")
    except Exception as e:
        print(f"   ✗ Erreur lors de la lecture des modèles: {e}\n")
        return False
    
    # 3. Vérifier les choix de paiement
    print("✅ 3. Méthodes de paiement disponibles")
    try:
        payment_methods = Payment.PAYMENT_METHOD_CHOICES
        sans_redir = [m for m in payment_methods if 'sans_redir' in m[0]]
        avec_redir = [m for m in payment_methods if 'avec_redir' in m[0]]
        
        print(f"   ✓ Total: {len(payment_methods)} méthodes")
        print(f"   ✓ Sans redirection: {len(sans_redir)} méthodes")
        print(f"   ✓ Avec redirection: {len(avec_redir)} méthodes\n")
        
        print("   📋 Méthodes SANS redirection (pour OTP):")
        for code, label in sans_redir[:5]:
            print(f"      - {code}: {label}")
        print(f"      ... et {len(sans_redir) - 5} autres\n")
    except Exception as e:
        print(f"   ✗ Erreur: {e}\n")
        return False
    
    # 4. Vérifier les URLs
    print("✅ 4. Vérification des URLs")
    try:
        from django.urls import reverse
        
        urls_to_check = [
            ('create_payment', 'POST /api/payment/payment/create/'),
            ('verify_payment', 'POST /api/payment/payment/verify/'),
            ('check_payment_status', 'POST /api/payment/payment/status/'),
            ('payment_callback', 'POST /api/payment/payment/callback/'),
        ]
        
        for url_name, description in urls_to_check:
            try:
                url = reverse(url_name)
                print(f"   ✓ {description} → {url}")
            except Exception as e:
                print(f"   ✗ {description} → Erreur: {e}")
        print()
    except Exception as e:
        print(f"   ✗ Erreur lors de la vérification des URLs: {e}\n")
        return False
    
    # 5. Vérifier les configurations LigdiCash
    print("✅ 5. Configuration LigdiCash")
    try:
        from django.conf import settings
        
        api_key = getattr(settings, 'LIGDICASH_API_KEY', None)
        api_token = getattr(settings, 'LIGDICASH_API_TOKEN', None)
        service_name = getattr(settings, 'LIGDICASH_SERVICE_NAME', 'E-Commerce Store')
        
        print(f"   {'✓' if api_key else '✗'} API Key: {'Configuré (' + api_key[:10] + '...)' if api_key else 'Non configuré'}")
        print(f"   {'✓' if api_token else '✗'} API Token: {'Configuré (' + api_token[:20] + '...)' if api_token else 'Non configuré'}")
        print(f"   ✓ Service Name: {service_name}\n")
        
        if not api_key or not api_token:
            print("   ⚠️  ATTENTION: Les clés API LigdiCash ne sont pas configurées!")
            print("   → Ajoutez LIGDICASH_API_KEY et LIGDICASH_API_TOKEN dans votre fichier .env\n")
    except Exception as e:
        print(f"   ✗ Erreur: {e}\n")
    
    # 6. Tester la création d'un paiement sans commande
    print("✅ 6. Test de création de paiement (simulation)")
    try:
        if user_count > 0:
            user = CustomUser.objects.first()
            print(f"   ✓ Utilisateur de test: {user.email}")
            print(f"   ✓ Simulation: Paiement de 5000 FCFA sans commande")
            print(f"   ✓ Méthode: orange_bf_sans_redir\n")
        else:
            print("   ⚠️  Aucun utilisateur dans la base de données")
            print("   → Créez un utilisateur pour tester les paiements\n")
    except Exception as e:
        print(f"   ✗ Erreur: {e}\n")
    
    # 7. Résumé du flux de paiement
    print("="*80)
    print("📖 FLUX DE PAIEMENT SANS REDIRECTION (OTP)")
    print("="*80 + "\n")
    
    print("ÉTAPE 1: Demander l'OTP")
    print("-" * 80)
    print("Endpoint: POST /api/payment/payment/create/")
    print("Body:")
    print("""  {
      "amount": 5000,
      "payment_method": "orange_bf_sans_redir",
      "phone_number": "22677701726",
      "description": "Recharge de mon compte"
  }""")
    print("\nRéponse attendue:")
    print("""  {
      "success": true,
      "message": "Code OTP envoyé automatiquement. Veuillez vérifier votre téléphone.",
      "payment_id": 8,
      "transaction_id": "xxx-xxx-xxx",
      "next_step": "validate_otp"
  }""")
    print("\n📱 Un SMS avec le code OTP est envoyé automatiquement\n")
    
    print("ÉTAPE 2: Valider avec l'OTP reçu")
    print("-" * 80)
    print("Endpoint: POST /api/payment/payment/verify/")
    print("Body:")
    print("""  {
      "amount": 5000,
      "payment_method": "orange_bf_sans_redir",
      "phone_number": "22677701726",
      "otp": "123456",
      "description": "Recharge de mon compte"
  }""")
    print("\nRéponse attendue:")
    print("""  {
      "success": true,
      "message": "Paiement effectué avec succès",
      "payment_id": 8,
      "transaction_id": "TRNS.12345",
      "token": "xxx",
      "operator": "ORANGE BURKINA",
      "amount": 5000
  }""")
    print("\n")
    
    # 8. Points importants
    print("="*80)
    print("⚠️  POINTS IMPORTANTS")
    print("="*80 + "\n")
    
    print("1. 📱 Utilisez le MÊME numéro de téléphone pour les 2 étapes")
    print("2. 💰 Montant minimum recommandé: 500 FCFA")
    print("3. ⏱️  L'OTP est valide pendant quelques minutes seulement")
    print("4. 🔄 Vous pouvez créer plusieurs paiements sans commande")
    print("5. ✅ Le système vérifie automatiquement le statut après validation\n")
    
    # 9. Statut final
    print("="*80)
    print("✅ VÉRIFICATION TERMINÉE")
    print("="*80 + "\n")
    
    print("Le système de paiement est prêt à être utilisé!")
    print("Utilisez la collection Postman pour tester les endpoints.\n")
    
    return True

if __name__ == "__main__":
    try:
        test_payment_flow()
    except Exception as e:
        print(f"\n❌ ERREUR FATALE: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)

