from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import Product
from .serializers import ProductSerializer, ProductListSerializer, ProductStockUpdateSerializer, ProductImageSerializer

@extend_schema_view(
    list=extend_schema(
        summary="Liste des produits",
        description="Récupère la liste des produits",
        tags=['Products']
    ),
    create=extend_schema(
        summary="Créer un produit",
        description="Crée un nouveau produit",
        tags=['Products']
    ),
    retrieve=extend_schema(
        summary="Détails d'un produit",
        description="Récupère les détails d'un produit",
        tags=['Products']
    ),
    update=extend_schema(
        summary="Modifier un produit",
        description="Met à jour un produit",
        tags=['Products']
    ),
    partial_update=extend_schema(
        summary="Modifier partiellement un produit",
        description="Met à jour partiellement un produit",
        tags=['Products']
    ),
    destroy=extend_schema(
        summary="Supprimer un produit",
        description="Supprime un produit",
        tags=['Products']
    )
)
class ProductViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des produits.
    
    Permet de créer, lire, modifier et supprimer des produits.
    Inclut des fonctionnalités de recherche, filtrage et gestion du stock.
    """
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Retourne tous les produits actifs"""
        return Product.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        """Utilise le bon serializer selon l'action"""
        if self.action == 'list':
            return ProductListSerializer
        elif self.action == 'upload_image':
            return ProductImageSerializer
        return ProductSerializer
    
    def get_serializer_context(self):
        """Ajoute le contexte de la requête pour les URLs d'images"""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Rechercher des produits par nom ou description"""
        query = request.query_params.get('q', '')
        if query:
            queryset = self.get_queryset().filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )
        else:
            queryset = self.get_queryset()
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def in_stock(self, request):
        """Produits en stock"""
        queryset = self.get_queryset().filter(stock_quantity__gt=0)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def out_of_stock(self, request):
        """Produits en rupture de stock"""
        queryset = self.get_queryset().filter(stock_quantity=0)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(exclude=True)
    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        """Mettre à jour le stock d'un produit"""
        product = self.get_object()
        serializer = ProductStockUpdateSerializer(product, data=request.data)
        
        if serializer.is_valid():
            serializer.save()
            return Response(
                ProductSerializer(product).data,
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @extend_schema(exclude=True)
    @action(detail=True, methods=['post'])
    def add_stock(self, request, pk=None):
        """Ajouter du stock à un produit"""
        product = self.get_object()
        quantity = request.data.get('quantity', 0)
        
        if quantity <= 0:
            return Response(
                {'error': 'La quantité doit être positive'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        product.add_stock(quantity)
        return Response(
            ProductSerializer(product).data,
            status=status.HTTP_200_OK
        )
    
    @extend_schema(exclude=True)
    @action(detail=True, methods=['post'])
    def reduce_stock(self, request, pk=None):
        """Réduire le stock d'un produit"""
        product = self.get_object()
        quantity = request.data.get('quantity', 0)
        
        if quantity <= 0:
            return Response(
                {'error': 'La quantité doit être positive'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if product.reduce_stock(quantity):
            return Response(
                ProductSerializer(product).data,
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {'error': 'Stock insuffisant'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @extend_schema(exclude=True)
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques des produits"""
        queryset = self.get_queryset()
        
        stats = {
            'total_products': queryset.count(),
            'active_products': queryset.filter(is_active=True).count(),
            'in_stock_products': queryset.filter(stock_quantity__gt=0).count(),
            'out_of_stock_products': queryset.filter(stock_quantity=0).count(),
            'total_stock_value': sum(product.price * product.stock_quantity for product in queryset),
        }
        
        return Response(stats)
    
    @extend_schema(
        summary="Upload d'image de produit",
        description="Upload une image pour un produit",
        tags=['Products'],
        request={'multipart/form-data': {'type': 'object', 'properties': {'image': {'type': 'string', 'format': 'binary'}}}}
    )
    @action(detail=True, methods=['post'], url_path='upload-image')
    def upload_image(self, request, pk=None):
        """Upload une image pour un produit"""
        product = self.get_object()
        serializer = ProductImageSerializer(product, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response(
                ProductSerializer(product, context=self.get_serializer_context()).data,
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @extend_schema(
        summary="Supprimer l'image d'un produit",
        description="Supprime l'image d'un produit",
        tags=['Products']
    )
    @action(detail=True, methods=['delete'], url_path='delete-image')
    def delete_image(self, request, pk=None):
        """Supprime l'image d'un produit"""
        product = self.get_object()
        
        if product.image:
            # Supprimer le fichier physique
            product.image.delete(save=False)
            product.image = None
            product.save()
            
            return Response(
                {'message': 'Image supprimée avec succès'},
                status=status.HTTP_200_OK
            )
        
        return Response(
            {'error': 'Aucune image à supprimer'},
            status=status.HTTP_400_BAD_REQUEST
        )