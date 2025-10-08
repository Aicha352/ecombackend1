from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import Order, OrderProduct
from .serializers import OrderSerializer, OrderCreateSerializer, OrderProductSerializer

@extend_schema_view(
    list=extend_schema(
        summary="Liste des commandes",
        description="Récupère les commandes de l'utilisateur",
        tags=['Orders']
    ),
    create=extend_schema(
        summary="Créer une commande",
        description="Crée une nouvelle commande",
        tags=['Orders']
    ),
    retrieve=extend_schema(
        summary="Détails d'une commande",
        description="Récupère les détails d'une commande",
        tags=['Orders']
    ),
    update=extend_schema(
        summary="Modifier une commande",
        description="Met à jour une commande",
        tags=['Orders']
    ),
    partial_update=extend_schema(
        summary="Modifier partiellement une commande",
        description="Met à jour partiellement une commande",
        tags=['Orders']
    ),
    destroy=extend_schema(
        summary="Supprimer une commande",
        description="Supprime une commande",
        tags=['Orders']
    )
)
class OrderViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des commandes.
    
    Permet de créer, lire, modifier et supprimer des commandes.
    Chaque utilisateur ne peut accéder qu'à ses propres commandes.
    """
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Retourne les commandes de l'utilisateur connecté"""
        return Order.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        """Utilise le bon serializer selon l'action"""
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer
    
    def perform_create(self, serializer):
        """Crée une nouvelle commande pour l'utilisateur connecté"""
        serializer.save(user=self.request.user)
    
    @extend_schema(exclude=True)
    @action(detail=True, methods=['post'])
    def add_product(self, request, pk=None):
        """Ajouter un produit à une commande"""
        order = self.get_object()
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)
        
        if not product_id:
            return Response(
                {'error': 'product_id est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            order_product, created = OrderProduct.objects.get_or_create(
                order=order,
                product_id=product_id,
                defaults={'quantity': quantity}
            )
            
            if not created:
                order_product.quantity += quantity
                order_product.save()
            
            order.calculate_total()
            
            return Response(
                OrderProductSerializer(order_product).data,
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @extend_schema(exclude=True)
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Mettre à jour le statut d'une commande"""
        order = self.get_object()
        new_status = request.data.get('status')
        
        if new_status not in [choice[0] for choice in Order.STATUS_CHOICES]:
            return Response(
                {'error': 'Statut invalide'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        order.status = new_status
        order.save()
        
        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_200_OK
        )
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def by_status(self, request):
        """Filtrer les commandes par statut"""
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = self.get_queryset().filter(status=status_filter)
        else:
            queryset = self.get_queryset()
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques des commandes de l'utilisateur"""
        queryset = self.get_queryset()
        
        stats = {
            'total_orders': queryset.count(),
            'pending_orders': queryset.filter(status='pending').count(),
            'processing_orders': queryset.filter(status='processing').count(),
            'shipped_orders': queryset.filter(status='shipped').count(),
            'delivered_orders': queryset.filter(status='delivered').count(),
            'cancelled_orders': queryset.filter(status='cancelled').count(),
            'total_amount': sum(order.total_amount for order in queryset),
        }
        
        return Response(stats)