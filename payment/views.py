from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Q
from django.shortcuts import render
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes
from .models import Payment
from .serializers import PaymentSerializer, PaymentCreateSerializer, PaymentUpdateSerializer

@extend_schema_view(
    list=extend_schema(
        summary="Liste des paiements",
        description="Récupère la liste des paiements",
        tags=['Payments']
    ),
    create=extend_schema(
        summary="Créer un paiement",
        description="Crée un nouveau paiement",
        tags=['Payments']
    ),
    retrieve=extend_schema(
        summary="Détails d'un paiement",
        description="Récupère les détails d'un paiement",
        tags=['Payments']
    ),
    update=extend_schema(
        summary="Modifier un paiement",
        description="Met à jour un paiement",
        tags=['Payments']
    ),
    partial_update=extend_schema(
        summary="Modifier partiellement un paiement",
        description="Met à jour partiellement un paiement",
        tags=['Payments']
    ),
    destroy=extend_schema(
        summary="Supprimer un paiement",
        description="Supprime un paiement",
        tags=['Payments']
    )
)
class PaymentViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des paiements.
    
    Permet de créer, lire, modifier et supprimer des paiements.
    Inclut des fonctionnalités de gestion des statuts de paiement.
    """
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Retourne les paiements de l'utilisateur connecté"""
        return Payment.objects.filter(order__user=self.request.user)
    
    def get_serializer_class(self):
        """Utilise le bon serializer selon l'action"""
        if self.action == 'create':
            return PaymentCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PaymentUpdateSerializer
        return PaymentSerializer
    
    @extend_schema(
        summary="Filtrer par statut",
        description="Filtre les paiements par statut",
        tags=['Payments'],
        parameters=[
            OpenApiParameter(
                name='status',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Statut du paiement'
            )
        ]
    )
    @action(detail=False, methods=['get'])
    def by_status(self, request):
        """Filtrer les paiements par statut"""
        status_filter = request.query_params.get('status')
        if status_filter:
            queryset = self.get_queryset().filter(status=status_filter)
        else:
            queryset = self.get_queryset()
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Filtrer par méthode de paiement",
        description="Filtre les paiements par méthode de paiement",
        tags=['Payments'],
        parameters=[
            OpenApiParameter(
                name='method',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Méthode de paiement'
            )
        ]
    )
    @action(detail=False, methods=['get'])
    def by_method(self, request):
        """Filtrer les paiements par méthode de paiement"""
        method_filter = request.query_params.get('method')
        if method_filter:
            queryset = self.get_queryset().filter(payment_method=method_filter)
        else:
            queryset = self.get_queryset()
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @extend_schema(
        summary="Mettre à jour le statut",
        description="Met à jour le statut d'un paiement",
        tags=['Payments']
    )
    @action(detail=True, methods=['post'])
    def update_status(self, request, pk=None):
        """Mettre à jour le statut d'un paiement"""
        payment = self.get_object()
        new_status = request.data.get('status')
        transaction_id = request.data.get('transaction_id')
        transaction_token = request.data.get('transaction_token')
        
        if not new_status:
            return Response(
                {'error': 'Le statut est requis'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        payment.status = new_status
        if transaction_id:
            payment.transaction_id = transaction_id
        if transaction_token:
            payment.transaction_token = transaction_token
        
        payment.save()
        
        return Response(
            PaymentSerializer(payment).data,
            status=status.HTTP_200_OK
        )
    
    @extend_schema(
        summary="Statistiques des paiements",
        description="Récupère les statistiques des paiements",
        tags=['Payments']
    )
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques des paiements"""
        queryset = self.get_queryset()
        
        stats = {
            'total_payments': queryset.count(),
            'completed_payments': queryset.filter(status='completed').count(),
            'pending_payments': queryset.filter(status='pending').count(),
            'failed_payments': queryset.filter(status='failed').count(),
            'total_amount': sum(payment.amount for payment in queryset.filter(status='completed')),
        }
        
        return Response(stats)


def payment_test_view(request):
    """Page de test pour les paiements"""
    return render(request, 'payment_test.html')