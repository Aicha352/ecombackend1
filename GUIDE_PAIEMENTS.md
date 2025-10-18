# 🔥 Guide Complet des Paiements - LigdiCash API

## 📍 NOUVEAUTÉS IMPORTANTES

✅ **Paiements SANS commande** : Vous pouvez maintenant payer sans créer de commande
✅ **Plusieurs paiements** : Plus de limite "un paiement par commande"
✅ **Endpoints séparés** : Plus clair et plus simple

---

## 🎯 Structure des Endpoints

### 1. Paiement SANS REDIRECTION (avec OTP)

#### **Étape 1 : Créer le paiement et demander l'OTP**
```http
POST /api/payment/payment/create/
```

**Body (SANS commande):**
```json
{
  "amount": 5000,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "description": "Recharge de mon compte"
}
```

**Body (AVEC commande):**
```json
{
  "order_id": 1,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456"
}
```

**Réponse:**
```json
{
  "success": true,
  "message": "Code OTP envoyé. Veuillez vérifier votre téléphone.",
  "payment_id": 15,
  "transaction_id": "abc-123-xyz",
  "next_step": "validate_otp"
}
```

#### **Étape 2 : Valider avec le code OTP**
```http
POST /api/payment/payment/verify/
```

**Body (SANS commande):**
```json
{
  "amount": 5000,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "otp": "123456",
  "description": "Recharge de mon compte"
}
```

**Body (AVEC commande):**
```json
{
  "order_id": 1,
  "amount": 5000,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "otp": "123456"
}
```

**Réponse réussie:**
```json
{
  "success": true,
  "message": "Paiement effectué avec succès",
  "payment_id": 15,
  "transaction_id": "def-456-uvw",
  "token": "LIGDICASH_TOKEN_12345"
}
```

---

### 2. Paiement AVEC REDIRECTION

#### **Créer le paiement**
```http
POST /api/payment/payment/create/
```

**Body (SANS commande):**
```json
{
  "amount": 10000,
  "payment_method": "orange_bf_avec_redir",
  "description": "Achat de crédit"
}
```

**Body (AVEC commande):**
```json
{
  "order_id": 1,
  "payment_method": "orange_bf_avec_redir"
}
```

**Réponse:**
```json
{
  "success": true,
  "message": "Lien de paiement généré avec succès",
  "payment_id": 16,
  "transaction_id": "ghi-789-rst",
  "payment_url": "https://app.ligdicash.com/pay?token=...",
  "token": "LIGDICASH_TOKEN_67890"
}
```

#### **Vérifier le statut après paiement**
```http
POST /api/payment/payment/status/
```

**Body:**
```json
{
  "payment_id": 16
}
```

**Réponse:**
```json
{
  "success": true,
  "payment_id": 16,
  "status": "completed",
  "transaction_status": "completed",
  "response_code": "00",
  "amount": 10000,
  "operator": "Orange Money",
  "customer": "22670123456"
}
```

---

## 📱 Moyens de Paiement Disponibles

### Burkina Faso
- `orange_bf_sans_redir` - Orange Money (Sans redirection) ⭐
- `moov_bf_sans_redir` - Moov Money (Sans redirection) ⭐
- `telecel_bf_sans_redir` - Telecel Money (Sans redirection) ⭐
- `orange_bf_avec_redir` - Orange Money (Avec redirection)
- `moov_bf_avec_redir` - Moov Money (Avec redirection)
- `telecel_bf_avec_redir` - Telecel Money (Avec redirection)

### Côte d'Ivoire
- `orange_ci_sans_redir` - Orange Money (Sans redirection)
- `mtn_ci_sans_redir` - MTN Mobile Money (Sans redirection)
- `moov_ci_sans_redir` - Moov Money (Sans redirection)
- `orange_ci_avec_redir` - Orange Money (Avec redirection)
- `mtn_ci_avec_redir` - MTN Mobile Money (Avec redirection)
- `moov_ci_avec_redir` - Moov Money (Avec redirection)

### Sénégal
- `orange_sn_sans_redir` - Orange Money (Sans redirection)
- `free_sn_sans_redir` - Free Money (Sans redirection)
- `tigo_sn_sans_redir` - Tigo Cash (Sans redirection)
- `orange_sn_avec_redir` - Orange Money (Avec redirection)
- `free_sn_avec_redir` - Free Money (Avec redirection)
- `tigo_sn_avec_redir` - Tigo Cash (Avec redirection)

*Et bien d'autres pour Mali, Niger, Togo, Bénin, RDC...*

---

## 💡 Cas d'Usage

### Cas 1 : Recharge de compte (sans commande)
```json
// Étape 1
POST /api/payment/payment/create/
{
  "amount": 5000,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "description": "Recharge compte"
}

// Étape 2
POST /api/payment/payment/verify/
{
  "amount": 5000,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "otp": "123456",
  "description": "Recharge compte"
}
```

### Cas 2 : Paiement d'une commande
```json
// Étape 1
POST /api/payment/payment/create/
{
  "order_id": 5,
  "payment_method": "moov_bf_sans_redir",
  "phone_number": "22660123456"
}

// Étape 2
POST /api/payment/payment/verify/
{
  "order_id": 5,
  "amount": 25000,
  "payment_method": "moov_bf_sans_redir",
  "phone_number": "22660123456",
  "otp": "654321"
}
```

### Cas 3 : Plusieurs paiements pour la même chose
```json
// Premier paiement partiel
POST /api/payment/payment/create/
{
  "amount": 2500,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "description": "Paiement partiel 1/4"
}

// Deuxième paiement partiel (même montant, pas de problème!)
POST /api/payment/payment/create/
{
  "amount": 2500,
  "payment_method": "orange_bf_sans_redir",
  "phone_number": "22670123456",
  "description": "Paiement partiel 2/4"
}
```

---

## ⚡ Récapitulatif des Endpoints

| Endpoint | Méthode | Usage |
|----------|---------|-------|
| `/api/payment/payment/create/` | POST | Créer un paiement et demander OTP |
| `/api/payment/payment/verify/` | POST | Valider avec le code OTP |
| `/api/payment/payment/status/` | POST | Vérifier le statut d'un paiement |
| `/api/payment/payment/callback/` | POST | Callback LigdiCash (automatique) |

---

## 🔐 Authentification

Tous les endpoints nécessitent un token JWT :

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Pour obtenir un token :
```http
POST /api/users/login/
{
  "email": "user@example.com",
  "password": "votre_mot_de_passe"
}
```

---

## 📦 Utilisation avec Postman

1. Importez le fichier `postman_payment_examples.json`
2. Créez un utilisateur ou connectez-vous
3. Copiez le token `access` dans la variable `{{access_token}}`
4. Testez les différents scénarios de paiement

---

## ✅ Avantages du nouveau système

✨ **Plus flexible** : Payez sans créer de commande  
✨ **Plus simple** : Endpoints clairs et séparés  
✨ **Plus puissant** : Plusieurs paiements possibles  
✨ **Mieux organisé** : Un endpoint = une action  

**Profitez-en ! 🚀**

