/**
 * Exemple d'utilisation de l'API de paiement LigdiCash
 * Ce fichier montre comment intégrer les paiements dans votre application frontend
 */

// Configuration
const API_BASE_URL = 'http://localhost:8000/api';
const API_TOKEN = 'your_jwt_token_here';

// ============================================================================
// 1. PAIEMENT SANS REDIRECTION (Recommandé pour le Burkina Faso)
// ============================================================================

/**
 * Étape 1: Demander un code OTP
 */
async function requestOTP(orderId, phoneNumber, paymentMethod) {
  try {
    const response = await fetch(`${API_BASE_URL}/payment/create/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_TOKEN}`
      },
      body: JSON.stringify({
        order_id: orderId,
        payment_method: paymentMethod,
        phone_number: phoneNumber
      })
    });

    const data = await response.json();

    if (data.success) {
      console.log('✅ Code OTP envoyé!');
      console.log('Payment ID:', data.payment_id);
      console.log('Transaction ID:', data.transaction_id);
      console.log('📱 Vérifiez votre téléphone pour le code OTP');
      
      // Afficher le formulaire de saisie de l'OTP
      showOTPForm(data.payment_id, orderId, phoneNumber, paymentMethod);
    } else {
      console.error('❌ Erreur:', data.detail);
      alert(data.detail);
    }
  } catch (error) {
    console.error('❌ Erreur lors de la demande d\'OTP:', error);
    alert('Erreur lors de la demande d\'OTP');
  }
}

/**
 * Étape 2: Valider l'OTP et effectuer le paiement
 */
async function validateOTP(paymentId, orderId, phoneNumber, paymentMethod, otp) {
  try {
    const response = await fetch(`${API_BASE_URL}/payment/create/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_TOKEN}`
      },
      body: JSON.stringify({
        order_id: orderId,
        payment_method: paymentMethod,
        phone_number: phoneNumber,
        otp: otp
      })
    });

    const data = await response.json();

    if (data.success) {
      console.log('✅ Paiement effectué avec succès!');
      console.log('Payment ID:', data.payment_id);
      console.log('Transaction ID:', data.transaction_id);
      console.log('Token:', data.token);
      
      // Rediriger vers la page de succès
      window.location.href = '/payment/success?payment_id=' + data.payment_id;
    } else {
      console.error('❌ Erreur:', data.detail);
      alert(data.detail);
    }
  } catch (error) {
    console.error('❌ Erreur lors de la validation:', error);
    alert('Erreur lors de la validation de l\'OTP');
  }
}

/**
 * Afficher le formulaire de saisie de l'OTP
 */
function showOTPForm(paymentId, orderId, phoneNumber, paymentMethod) {
  const otpForm = document.createElement('div');
  otpForm.className = 'otp-form';
  otpForm.innerHTML = `
    <div class="modal">
      <div class="modal-content">
        <h2>Entrez votre code OTP</h2>
        <p>Un code OTP a été envoyé au <strong>${phoneNumber}</strong></p>
        <input 
          type="text" 
          id="otp-input" 
          placeholder="Code OTP à 6 chiffres" 
          maxlength="6"
          autocomplete="off"
        />
        <div class="buttons">
          <button onclick="validateOTP(
            ${paymentId}, 
            ${orderId}, 
            '${phoneNumber}', 
            '${paymentMethod}',
            document.getElementById('otp-input').value
          )">
            Valider le paiement
          </button>
          <button onclick="document.querySelector('.otp-form').remove()">
            Annuler
          </button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(otpForm);
}

// ============================================================================
// 2. PAIEMENT AVEC REDIRECTION
// ============================================================================

/**
 * Créer un paiement avec redirection
 */
async function createPaymentWithRedirect(orderId, paymentMethod) {
  try {
    const response = await fetch(`${API_BASE_URL}/payment/create/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_TOKEN}`
      },
      body: JSON.stringify({
        order_id: orderId,
        payment_method: paymentMethod
      })
    });

    const data = await response.json();

    if (data.success) {
      console.log('✅ Lien de paiement généré!');
      console.log('Payment URL:', data.payment_url);
      console.log('Token:', data.token);
      
      // Rediriger vers la page de paiement LigdiCash
      window.location.href = data.payment_url;
    } else {
      console.error('❌ Erreur:', data.detail);
      alert(data.detail);
    }
  } catch (error) {
    console.error('❌ Erreur lors de la création du paiement:', error);
    alert('Erreur lors de la création du paiement');
  }
}

// ============================================================================
// 3. VÉRIFIER LE STATUT D'UN PAIEMENT
// ============================================================================

/**
 * Vérifier le statut d'un paiement
 */
async function verifyPayment(paymentId) {
  try {
    const response = await fetch(`${API_BASE_URL}/payment/verify/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${API_TOKEN}`
      },
      body: JSON.stringify({
        payment_id: paymentId
      })
    });

    const data = await response.json();

    if (data.success) {
      console.log('✅ Statut du paiement:');
      console.log('Payment ID:', data.payment_id);
      console.log('Status:', data.status);
      console.log('Transaction Status:', data.transaction_status);
      console.log('Amount:', data.amount);
      console.log('Operator:', data.operator);
      console.log('Customer:', data.customer);
      
      return data;
    } else {
      console.error('❌ Erreur:', data.detail);
      return null;
    }
  } catch (error) {
    console.error('❌ Erreur lors de la vérification:', error);
    return null;
  }
}

// ============================================================================
// 4. EXEMPLE D'UTILISATION COMPLET
// ============================================================================

/**
 * Exemple: Paiement sans redirection (Burkina Faso)
 */
async function examplePaymentWithoutRedirect() {
  const orderId = 1;
  const phoneNumber = '22670123456';
  const paymentMethod = 'orange_bf_sans_redir'; // Orange Money Burkina Faso (Sans redirection)
  
  // Étape 1: Demander l'OTP
  await requestOTP(orderId, phoneNumber, paymentMethod);
  
  // L'utilisateur entre l'OTP dans le formulaire
  // Étape 2: L'OTP est validé via validateOTP()
}

/**
 * Exemple: Paiement avec redirection
 */
async function examplePaymentWithRedirect() {
  const orderId = 1;
  const paymentMethod = 'orange_bf_avec_redir'; // Orange Money Burkina Faso (Avec redirection)
  
  // Créer le paiement et rediriger
  await createPaymentWithRedirect(orderId, paymentMethod);
}

/**
 * Exemple: Vérifier un paiement après retour
 */
async function exampleVerifyPayment() {
  const paymentId = 123;
  
  // Vérifier le statut
  const paymentStatus = await verifyPayment(paymentId);
  
  if (paymentStatus && paymentStatus.status === 'completed') {
    console.log('✅ Paiement confirmé!');
    // Mettre à jour l'interface utilisateur
  } else {
    console.log('⏳ Paiement en attente...');
  }
}

// ============================================================================
// 5. INTERFACE UTILISATEUR (HTML)
// ============================================================================

const paymentMethodsHTML = `
  <div class="payment-methods">
    <h2>Choisissez votre moyen de paiement</h2>
    
    <div class="country-section">
      <h3>🇧🇫 Burkina Faso</h3>
      <div class="payment-options">
        <button onclick="requestOTP(1, '22670123456', 'orange_bf_sans_redir')">
          Orange Money (Sans redirection)
        </button>
        <button onclick="requestOTP(1, '22670123456', 'moov_bf_sans_redir')">
          Moov Money (Sans redirection)
        </button>
        <button onclick="requestOTP(1, '22670123456', 'telecel_bf_sans_redir')">
          Telecel Money (Sans redirection)
        </button>
        <button onclick="createPaymentWithRedirect(1, 'orange_bf_avec_redir')">
          Orange Money (Avec redirection)
        </button>
      </div>
    </div>
    
    <div class="country-section">
      <h3>🇨🇮 Côte d'Ivoire</h3>
      <div class="payment-options">
        <button onclick="createPaymentWithRedirect(1, 'orange_ci_sans_redir')">
          Orange Money (Sans redirection)
        </button>
        <button onclick="createPaymentWithRedirect(1, 'mtn_ci_sans_redir')">
          MTN Mobile Money (Sans redirection)
        </button>
        <button onclick="createPaymentWithRedirect(1, 'orange_ci_avec_redir')">
          Orange Money (Avec redirection)
        </button>
      </div>
    </div>
    
    <!-- Ajoutez d'autres pays ici -->
  </div>
`;

// ============================================================================
// 6. STYLES CSS (Optionnel)
// ============================================================================

const styles = `
  .payment-methods {
    max-width: 800px;
    margin: 0 auto;
    padding: 20px;
  }
  
  .country-section {
    margin-bottom: 30px;
    padding: 20px;
    border: 1px solid #ddd;
    border-radius: 8px;
  }
  
  .country-section h3 {
    margin-top: 0;
  }
  
  .payment-options {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 10px;
  }
  
  .payment-options button {
    padding: 15px;
    background: #007bff;
    color: white;
    border: none;
    border-radius: 5px;
    cursor: pointer;
    font-size: 14px;
    transition: background 0.3s;
  }
  
  .payment-options button:hover {
    background: #0056b3;
  }
  
  .modal {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.5);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 1000;
  }
  
  .modal-content {
    background: white;
    padding: 30px;
    border-radius: 10px;
    max-width: 400px;
    width: 90%;
  }
  
  .modal-content h2 {
    margin-top: 0;
  }
  
  .modal-content input {
    width: 100%;
    padding: 12px;
    margin: 10px 0;
    border: 1px solid #ddd;
    border-radius: 5px;
    font-size: 18px;
    text-align: center;
    letter-spacing: 5px;
  }
  
  .buttons {
    display: flex;
    gap: 10px;
    margin-top: 20px;
  }
  
  .buttons button {
    flex: 1;
    padding: 12px;
    border: none;
    border-radius: 5px;
    cursor: pointer;
    font-size: 16px;
  }
  
  .buttons button:first-child {
    background: #28a745;
    color: white;
  }
  
  .buttons button:last-child {
    background: #6c757d;
    color: white;
  }
`;

// Injecter les styles
const styleSheet = document.createElement('style');
styleSheet.textContent = styles;
document.head.appendChild(styleSheet);

