"""
Vues pour gérer les commandes et leurs paiements
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.db.models import Q, Prefetch
from orders.models import Order, OrderProduct
from payment.models import Payment
from drf_spectacular.utils import extend_schema

class OrderListView(APIView):
    """
    Liste des commandes avec leurs paiements
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Liste des commandes",
        description="Récupère la liste des commandes avec leurs statuts de paiement",
        tags=['Orders']
    )
    def get(self, request):
        try:
            user = request.user
            
            # Récupérer les commandes avec leurs paiements
            orders = Order.objects.filter(user=user).prefetch_related(
                Prefetch('order_products'),
                Prefetch('payment', to_attr='payment_info')
            ).order_by('-created_at')
            
            # Formater les données
            orders_data = []
            for order in orders:
                # Récupérer les produits de la commande
                products = []
                for order_product in order.order_products.all():
                    products.append({
                        'id': order_product.product.id,
                        'name': order_product.product.name,
                        'quantity': order_product.quantity,
                        'price': float(order_product.product.price),
                        'subtotal': float(order_product.subtotal)
                    })
                
                # Récupérer le paiement associé
                payment_info = None
                try:
                    payment = order.payment
                    payment_info = {
                        'id': payment.id,
                        'status': payment.status,
                        'payment_method': payment.get_payment_method_display(),
                        'transaction_id': payment.transaction_id,
                        'transaction_token': payment.transaction_token,
                        'created_at': payment.created_at,
                        'updated_at': payment.updated_at
                    }
                except:
                    pass
                
                orders_data.append({
                    'id': order.id,
                    'order_date': order.order_date,
                    'status': order.status,
                    'status_display': order.get_status_display(),
                    'total_amount': float(order.total_amount),
                    'products': products,
                    'payment': payment_info,
                    'created_at': order.created_at,
                    'updated_at': order.updated_at
                })
            
            return Response({
                'success': True,
                'count': len(orders_data),
                'orders': orders_data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

