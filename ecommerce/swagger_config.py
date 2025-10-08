"""
Configuration pour filtrer les endpoints Swagger
"""
from drf_spectacular.utils import extend_schema
from drf_spectacular.openapi import AutoSchema

class FilteredSchema(AutoSchema):
    """
    Schema personnalisé qui filtre les endpoints non essentiels
    """
    
    # Endpoints essentiels à afficher
    ESSENTIAL_ENDPOINTS = [
        # Authentication
        'login',
        'logout', 
        'token/refresh',
        'users/',
        'users/me/',
        
        # Products essentiels
        'products/',
        'products/{id}/',
        
        # Orders essentiels  
        'orders/',
        'orders/{id}/',
    ]
    
    # Actions non essentielles à masquer
    HIDDEN_ACTIONS = [
        'add_product',
        'update_status', 
        'by_status',
        'stats',
        'search',
        'in_stock',
        'out_of_stock',
        'update_stock',
        'add_stock',
        'reduce_stock',
    ]
    
    def get_operation_id(self, path, method):
        """Génère l'ID de l'opération"""
        operation_id = super().get_operation_id(path, method)
        
        # Masquer les actions non essentielles
        for hidden_action in self.HIDDEN_ACTIONS:
            if hidden_action in operation_id:
                return None
                
        return operation_id
    
    def get_operation(self, path, method):
        """Filtre les opérations non essentielles"""
        operation = super().get_operation(path, method)
        
        if operation is None:
            return None
            
        # Vérifier si l'endpoint est essentiel
        path_clean = path.replace('/api/', '').rstrip('/')
        if not any(essential in path_clean for essential in self.ESSENTIAL_ENDPOINTS):
            return None
            
        return operation

