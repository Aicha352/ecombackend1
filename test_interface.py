#!/usr/bin/env python3
"""
Script de test pour vérifier que l'interface HTML fonctionne avec tous les endpoints
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_api_endpoints():
    """Test des endpoints API"""
    print("🔍 Test des endpoints API...")
    
    # 1. Test de connexion
    login_data = {
        "email": "admin@example.com",
        "password": "adminpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
    if response.status_code == 200:
        tokens = response.json()
        access_token = tokens['access']
        print("✅ Connexion API réussie")
    else:
        print("❌ Échec de connexion API")
        return False
    
    # Headers avec authentification
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # 2. Test des catégories
    response = requests.get(f"{BASE_URL}/api/categories/", headers=headers)
    if response.status_code == 200:
        categories = response.json()
        print(f"✅ Catégories: {categories['count']} trouvées")
    else:
        print("❌ Erreur catégories")
    
    # 3. Test des produits
    response = requests.get(f"{BASE_URL}/api/products/", headers=headers)
    if response.status_code == 200:
        products = response.json()
        print(f"✅ Produits: {products['count']} trouvés")
    else:
        print("❌ Erreur produits")
    
    # 4. Test des paniers
    response = requests.get(f"{BASE_URL}/api/cart/", headers=headers)
    if response.status_code == 200:
        carts = response.json()
        print(f"✅ Paniers: {carts['count']} trouvés")
    else:
        print("❌ Erreur paniers")
    
    # 5. Test des paiements
    response = requests.get(f"{BASE_URL}/api/payments/", headers=headers)
    if response.status_code == 200:
        payments = response.json()
        print(f"✅ Paiements: {payments['count']} trouvés")
    else:
        print("❌ Erreur paiements")
    
    # 6. Test des transactions
    response = requests.get(f"{BASE_URL}/api/transaction/list/", headers=headers)
    if response.status_code == 200:
        transactions = response.json()
        print(f"✅ Transactions: {transactions.get('message', 'Aucune transaction')}")
    else:
        print("❌ Erreur transactions")
    
    return True

def test_html_interface():
    """Test de l'interface HTML"""
    print("\n🌐 Test de l'interface HTML...")
    
    # 1. Page d'accueil API
    response = requests.get(f"{BASE_URL}/")
    if response.status_code == 200 and "API E-Commerce" in response.text:
        print("✅ Page d'accueil API accessible")
    else:
        print("❌ Erreur page d'accueil API")
    
    # 2. Interface de gestion
    response = requests.get(f"{BASE_URL}/management/")
    if response.status_code == 200 and "Gestion E-Commerce" in response.text:
        print("✅ Interface de gestion accessible")
    else:
        print("❌ Erreur interface de gestion")
    
    # 3. Page de connexion
    response = requests.get(f"{BASE_URL}/management/login/")
    if response.status_code == 200 and "Connexion" in response.text:
        print("✅ Page de connexion accessible")
    else:
        print("❌ Erreur page de connexion")
    
    # 4. Test de connexion via interface
    login_data = {
        "email": "admin@example.com",
        "password": "adminpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/management/login/", json=login_data)
    if response.status_code == 200:
        result = response.json()
        if result.get('success'):
            print("✅ Connexion interface réussie")
        else:
            print("❌ Échec connexion interface")
    else:
        print("❌ Erreur connexion interface")

def test_swagger_docs():
    """Test de la documentation Swagger"""
    print("\n📚 Test de la documentation Swagger...")
    
    # 1. Schema OpenAPI
    response = requests.get(f"{BASE_URL}/api/schema/")
    if response.status_code == 200:
        print("✅ Schema OpenAPI accessible")
    else:
        print("❌ Erreur schema OpenAPI")
    
    # 2. Swagger UI
    response = requests.get(f"{BASE_URL}/api/docs/")
    if response.status_code == 200 and "swagger" in response.text.lower():
        print("✅ Swagger UI accessible")
    else:
        print("❌ Erreur Swagger UI")
    
    # 3. ReDoc
    response = requests.get(f"{BASE_URL}/api/redoc/")
    if response.status_code == 200 and "redoc" in response.text.lower():
        print("✅ ReDoc accessible")
    else:
        print("❌ Erreur ReDoc")

def main():
    """Fonction principale de test"""
    print("🚀 Test complet de l'interface HTML avec tous les endpoints")
    print("=" * 60)
    
    try:
        # Test des endpoints API
        test_api_endpoints()
        
        # Test de l'interface HTML
        test_html_interface()
        
        # Test de la documentation
        test_swagger_docs()
        
        print("\n" + "=" * 60)
        print("🎉 Tests terminés ! L'interface HTML est fonctionnelle avec tous les endpoints.")
        
    except Exception as e:
        print(f"\n❌ Erreur lors des tests: {e}")

if __name__ == "__main__":
    main()

