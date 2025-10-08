from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import PaymentViewSet
from .transaction_views import (
    CreateTransactionView, 
    CallbackTransactionView, 
    GetTransactionsView,
    CheckoutCartView,
    LigdicashCallbackView,
    VerifyTransactionView
)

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
] + router.urls
