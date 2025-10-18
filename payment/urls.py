from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import PaymentViewSet, payment_test_view
from .transaction_views import (
    CreateTransactionView, 
    CallbackTransactionView, 
    GetTransactionsView,
    CheckoutCartView,
    LigdicashCallbackView,
    VerifyTransactionView
)
from .payment_views import (
    CreatePaymentView,
    PaymentCallbackView,
    VerifyPaymentView,
    CheckPaymentStatusView
)
from .cart_payment_views import CreateOrderAndPaymentView
from .order_views import OrderListView

router = DefaultRouter()
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    # URLs pour les transactions
    path('transaction/create/', CreateTransactionView.as_view(), name='create_transaction'),
    path('transaction/callback/', CallbackTransactionView.as_view(), name='callback_transaction'),
    path('transaction/list/', GetTransactionsView.as_view(), name='list_transactions'),
    path('transaction/verify/<str:transaction_id>/', VerifyTransactionView.as_view(), name='verify_transaction'),
    
    # URLs pour le paiement du panier avec LigdiCash
    path('checkout/cart/', CheckoutCartView.as_view(), name='checkout_cart'),
    path('transaction/ligdicash/callback/', LigdicashCallbackView.as_view(), name='ligdicash_callback'),
    
    # URLs pour les nouveaux paiements (avec et sans redirection)
    path('payment/create/', CreatePaymentView.as_view(), name='create_payment'),
    path('payment/create-from-cart/', CreateOrderAndPaymentView.as_view(), name='create_payment_from_cart'),
    path('payment/callback/', PaymentCallbackView.as_view(), name='payment_callback'),
    path('payment/verify/', VerifyPaymentView.as_view(), name='verify_payment'),  # Valider avec OTP
    path('payment/status/', CheckPaymentStatusView.as_view(), name='check_payment_status'),  # Vérifier statut
    
    # Page de test
    path('payment/test/', payment_test_view, name='payment_test'),
] + router.urls
