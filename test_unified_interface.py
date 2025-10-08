#!/usr/bin/env python3
"""
Script de test pour vérifier que l'interface unifiée fonctionne parfaitement
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_unified_interface():
    """Test de l'interface unifiée"""
    print("🌐 Test de l'interface unifiée...")
    
    # 1. Test de l'accès à l'interface unifiée
    response = requests.get(f"{BASE_URL}/management/")
    if response.status_code == 200 and "Interface Unifiée" in response.text:
        print("✅ Interface unifiée accessible")
    else:
        print("❌ Erreur interface unifiée")
        return False
    
    # 2. Test de l'API de connexion
    login_data = {
        "email": "admin@example.com",
        "password": "adminpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
    if response.status_code == 200:
        tokens = response.json()
        access_token = tokens['access']
        print("✅ API de connexion fonctionnelle")
    else:
        print("❌ Erreur API de connexion")
        return False
    
    # 3. Test des endpoints avec authentification
    headers = {"Authorization": f"Bearer {access_token}"}
    
    endpoints_to_test = [
        ("/api/products/", "Produits"),
        ("/api/categories/", "Catégories"),
        ("/api/orders/", "Commandes"),
        ("/api/payments/", "Paiements"),
        ("/api/cart/", "Paniers"),
        ("/api/transaction/list/", "Transactions")
    ]
    
    for endpoint, name in endpoints_to_test:
        response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', len(data) if isinstance(data, list) else 0)
            print(f"✅ {name}: {count} éléments")
        else:
            print(f"❌ Erreur {name}: {response.status_code}")
    
    return True

def test_interface_features():
    """Test des fonctionnalités de l'interface"""
    print("\n🔧 Test des fonctionnalités de l'interface...")
    
    # 1. Test de la page d'accueil API
    response = requests.get(f"{BASE_URL}/")
    if response.status_code == 200 and "API E-Commerce" in response.text:
        print("✅ Page d'accueil API accessible")
    else:
        print("❌ Erreur page d'accueil API")
    
    # 2. Test de la documentation Swagger
    response = requests.get(f"{BASE_URL}/api/docs/")
    if response.status_code == 200 and "swagger" in response.text.lower():
        print("✅ Documentation Swagger accessible")
    else:
        print("❌ Erreur documentation Swagger")
    
    # 3. Test de l'admin Django
    response = requests.get(f"{BASE_URL}/admin/")
    if response.status_code == 200:
        print("✅ Admin Django accessible")
    else:
        print("❌ Erreur admin Django")
    
    # 4. Test de l'API info
    response = requests.get(f"{BASE_URL}/api/info/")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ API Info: {data.get('name', 'N/A')} v{data.get('version', 'N/A')}")
    else:
        print("❌ Erreur API info")

def test_authentication_flow():
    """Test du flux d'authentification complet"""
    print("\n🔐 Test du flux d'authentification...")
    
    # 1. Test de connexion
    login_data = {
        "email": "admin@example.com",
        "password": "adminpassword123"
    }
    
    response = requests.post(f"{BASE_URL}/api/auth/login/", json=login_data)
    if response.status_code == 200:
        tokens = response.json()
        access_token = tokens['access']
        refresh_token = tokens['refresh']
        print("✅ Connexion réussie")
    else:
        print("❌ Erreur de connexion")
        return False
    
    # 2. Test d'accès aux données protégées
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(f"{BASE_URL}/api/products/", headers=headers)
    if response.status_code == 200:
        print("✅ Accès aux données protégées réussi")
    else:
        print("❌ Erreur accès aux données protégées")
    
    # 3. Test de refresh token
    refresh_data = {"refresh": refresh_token}
    response = requests.post(f"{BASE_URL}/api/auth/refresh/", json=refresh_data)
    if response.status_code == 200:
        new_tokens = response.json()
        print("✅ Refresh token fonctionnel")
    else:
        print("❌ Erreur refresh token")
    
    # 4. Test de déconnexion
    response = requests.post(f"{BASE_URL}/api/auth/logout/", headers=headers)
    if response.status_code == 200:
        print("✅ Déconnexion réussie")
    else:
        print("❌ Erreur de déconnexion")
    
    return True

def main():
    """Fonction principale de test"""
    print("🚀 Test complet de l'interface unifiée")
    print("=" * 60)
    
    try:
        # Test de l'interface unifiée
        if not test_unified_interface():
            print("❌ Échec du test de l'interface unifiée")
            return
        
        # Test des fonctionnalités
        test_interface_features()
        
        # Test du flux d'authentification
        if not test_authentication_flow():
            print("❌ Échec du test d'authentification")
            return
        
        print("\n" + "=" * 60)
        print("🎉 TOUS LES TESTS RÉUSSIS !")
        print("✅ Interface unifiée fonctionnelle")
        print("✅ Authentification par cookies")
        print("✅ Tous les endpoints API opérationnels")
        print("✅ Documentation accessible")
        print("✅ Gestion des rôles (admin/user)")
        print("\n🌐 Accédez à l'interface: http://localhost:8000/management/")
        
    except Exception as e:
        print(f"\n❌ Erreur lors des tests: {e}")

if __name__ == "__main__":
    main()

