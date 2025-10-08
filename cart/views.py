from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import Cart, CartProducts
from .serializers import CartSerializer, CartCreateSerializer, CartProductsSerializer

@extend_schema_view(
    list=extend_schema(
        summary="Liste des paniers",
        description="Récupère la liste des paniers de l'utilisateur",
        tags=['Cart']
    ),
    create=extend_schema(
        summary="Créer un panier",
        description="Crée un nouveau panier",
        tags=['Cart']
    ),
    retrieve=extend_schema(
        summary="Détails d'un panier",
        description="Récupère les détails d'un panier",
        tags=['Cart']
    ),
    update=extend_schema(
        summary="Modifier un panier",
        description="Met à jour un panier",
        tags=['Cart']
    ),
    partial_update=extend_schema(
        summary="Modifier partiellement un panier",
        description="Met à jour partiellement un panier",
        tags=['Cart']
    ),
    destroy=extend_schema(
        summary="Supprimer un panier",
        description="Supprime un panier",
        tags=['Cart']
    )
)
class CartViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des paniers.
    
    Permet de créer, lire, modifier et supprimer des paniers.
    Inclut des fonctionnalités de gestion des produits dans le panier.
    """
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Retourne les paniers de l'utilisateur connecté"""
        return Cart.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        """Utilise le bon serializer selon l'action"""
        if self.action == 'create':
            return CartCreateSerializer
        return CartSerializer
    
    def perform_create(self, serializer):
        """Assigne l'utilisateur au panier lors de la création"""
        serializer.save(user=self.request.user)
    
    @extend_schema(
        summary="Ajouter un produit au panier",
        description="Ajoute un produit au panier",
        tags=['Cart']
    )
    @action(detail=True, methods=['post'])
    def add_product(self, request, pk=None):
        """Ajouter un produit au panier"""
        cart = self.get_object()
        product_id = request.data.get('product_id')
        quantity = request.data.get('quantity', 1)
        
        if not product_id:
            return Response(
                {'error': 'product_id est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            cart_product, created = CartProducts.objects.get_or_create(
                cart=cart,
                product_id=product_id,
                defaults={'quantity': quantity}
            )
            
            if not created:
                cart_product.quantity += quantity
                cart_product.save()
            
            cart.calculate_total()
            
            return Response(
                CartProductsSerializer(cart_product).data,
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @extend_schema(
        summary="Supprimer un produit du panier",
        description="Supprime un produit du panier",
        tags=['Cart']
    )
    @action(detail=True, methods=['delete'])
    def remove_product(self, request, pk=None):
        """Supprimer un produit du panier"""
        cart = self.get_object()
        product_id = request.data.get('product_id')
        
        if not product_id:
            return Response(
                {'error': 'product_id est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            cart_product = CartProducts.objects.get(cart=cart, product_id=product_id)
            cart_product.delete()
            cart.calculate_total()
            
            return Response(
                {'message': 'Produit supprimé du panier'},
                status=status.HTTP_200_OK
            )
        except CartProducts.DoesNotExist:
            return Response(
                {'error': 'Produit non trouvé dans le panier'}, 
                status=status.HTTP_404_NOT_FOUND
            )
    
    @extend_schema(
        summary="Vider le panier",
        description="Supprime tous les produits du panier",
        tags=['Cart']
    )
    @action(detail=True, methods=['post'])
    def clear(self, request, pk=None):
        """Vider le panier"""
        cart = self.get_object()
        cart.cart_products.all().delete()
        cart.calculate_total()
        
        return Response(
            {'message': 'Panier vidé'},
            status=status.HTTP_200_OK
        )
    
    @extend_schema(
        summary="Statistiques du panier",
        description="Récupère les statistiques du panier",
        tags=['Cart']
    )
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques des paniers de l'utilisateur"""
        queryset = self.get_queryset()
        
        stats = {
            'total_carts': queryset.count(),
            'active_carts': queryset.filter(is_active=True).count(),
            'total_items': sum(cart.cart_products.count() for cart in queryset),
        }
        
        return Response(stats)