from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import Category
from .serializers import CategorySerializer, CategoryListSerializer

@extend_schema_view(
    list=extend_schema(
        summary="Liste des catégories",
        description="Récupère la liste des catégories",
        tags=['Categories']
    ),
    create=extend_schema(
        summary="Créer une catégorie",
        description="Crée une nouvelle catégorie",
        tags=['Categories']
    ),
    retrieve=extend_schema(
        summary="Détails d'une catégorie",
        description="Récupère les détails d'une catégorie",
        tags=['Categories']
    ),
    update=extend_schema(
        summary="Modifier une catégorie",
        description="Met à jour une catégorie",
        tags=['Categories']
    ),
    partial_update=extend_schema(
        summary="Modifier partiellement une catégorie",
        description="Met à jour partiellement une catégorie",
        tags=['Categories']
    ),
    destroy=extend_schema(
        summary="Supprimer une catégorie",
        description="Supprime une catégorie",
        tags=['Categories']
    )
)
class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des catégories.
    
    Permet de créer, lire, modifier et supprimer des catégories.
    Inclut des fonctionnalités de recherche et filtrage.
    """
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Retourne toutes les catégories actives"""
        return Category.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        """Utilise le bon serializer selon l'action"""
        if self.action == 'list':
            return CategoryListSerializer
        return CategorySerializer
    
    @extend_schema(
        summary="Rechercher des catégories",
        description="Recherche des catégories par nom ou description",
        tags=['Categories'],
        parameters=[
            OpenApiParameter(
                name='q',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Terme de recherche'
            )
        ]
    )
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Rechercher des catégories par nom ou description"""
        query = request.query_params.get('q', '')
        if query:
            queryset = self.get_queryset().filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )
        else:
            queryset = self.get_queryset()
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Statistiques des catégories",
        description="Récupère les statistiques des catégories",
        tags=['Categories']
    )
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques des catégories"""
        queryset = self.get_queryset()
        
        stats = {
            'total_categories': queryset.count(),
            'active_categories': queryset.filter(is_active=True).count(),
        }
        
        return Response(stats)