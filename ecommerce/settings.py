"""
Django settings for dcdbackend project.
Configuration S3 corrigée — Utilise S3 uniquement en production (DEBUG=False)
"""

from pathlib import Path
import dj_database_url
import os
from dotenv import load_dotenv
from datetime import timedelta
from django.core.mail import get_connection
# Charger les variables d'environnement
load_dotenv()

# Chemin de base du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Clé secrète (à changer en production !)
SECRET_KEY = os.environ.get(
    'SECRET_KEY', 'django-insecure-change-me-in-production!')

# Mode debug - FORCER le mode debug à True en développement
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
# Hôtes autorisés
ALLOWED_HOSTS = [host.strip() for host in os.environ.get(
    'ALLOWED_HOSTS', '').split(',') if host.strip()]
if DEBUG:
    ALLOWED_HOSTS.extend(['localhost', '127.0.0.1', '0.0.0.0'])

# Applications installées
INSTALLED_APPS = [
    'django.contrib.sites',
    'django.contrib.admin',
    'django.contrib.auth',
    'djoser',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'storages',  # Pour S3
    'rest_framework',
    'Users',
    'orders',  # Application des commandes
    'products',  # Application des produits
    'category',  # Application des catégories
    'cart',  # Application des paniers
    'payment',  # Application des paiements
    'rest_framework_simplejwt.token_blacklist',
    'drf_spectacular',
    'corsheaders',
]



# ========================
# 🔐 CORS & CSRF — URLs CORRIGÉES
# ========================
CSRF_TRUSTED_ORIGINS = [
    'http://192.168.11.192:8000',
    'http://localhost:8000',
    'https://ig8s484og884kw0o04w80g4c.92.118.56.22.sslip.io'
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'ecommerce.urls'

# Documentation API (drf-spectacular)
SPECTACULAR_SETTINGS = {
    'TITLE': 'E-Commerce API - Routes Essentielles',
    'DESCRIPTION': 'API E-Commerce - Gestion des utilisateurs, produits et commandes',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': True,
    'COMPONENT_SPLIT_REQUEST': False,
    'SCHEMA_PATH_PREFIX': '/api/docs/',
    'DEFAULT_GENERATOR_CLASS': 'drf_spectacular.generators.SchemaGenerator',
    'SERVE_PERMISSIONS': ['rest_framework.permissions.AllowAny'],
    'SERVE_AUTHENTICATION': None,
    'SWAGGER_UI_SETTINGS': {
        'deepLinking': True,
        'persistAuthorization': True,
        'displayOperationId': False,
        'filter': True,
        'showExtensions': False,
        'showCommonExtensions': False,
        'docExpansion': 'list',
        'operationsSorter': 'alpha',
        'tagsSorter': 'alpha',
    },
    'REDOC_UI_SETTINGS': {
        'hideDownloadButton': True,
        'hideHostname': False,
        'hideLoading': False,
        'nativeScrollbars': False,
        'disableSearch': False,
        'onlySpecified': False,
    },
    'TAGS': [
        {'name': 'Authentication', 'description': 'Authentification (Login, Logout, Register, Refresh)'},
        {'name': 'Products', 'description': 'Gestion des produits'},
        {'name': 'Orders', 'description': 'Gestion des commandes'},
    ],
    'PREPROCESSING_HOOKS': [],
    'POSTPROCESSING_HOOKS': [],
}

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecommerce.wsgi.application'

# ========================
# 🗃️ Base de données
# ========================
if DEBUG:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': dj_database_url.config(
            default=os.environ.get("DATABASE_URL"),
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
    
USE_S3 = os.getenv('USE_S3', 'False') == 'True'

if USE_S3:

    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_ENDPOINT_URL = os.environ.get('AWS_S3_ENDPOINT_URL')
    AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME')
    AWS_QUERYSTRING_AUTH = os.environ.get(
        'AWS_QUERYSTRING_AUTH', 'False') == 'True'
    AWS_S3_FILE_OVERWRITE = os.environ.get(
        'AWS_S3_FILE_OVERWRITE', 'False') == 'True'

    # Configuration des storages S3
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
            "OPTIONS": {
                "access_key": AWS_ACCESS_KEY_ID,
                "secret_key": AWS_SECRET_ACCESS_KEY,
                "bucket_name": AWS_STORAGE_BUCKET_NAME,
                "endpoint_url": AWS_S3_ENDPOINT_URL,
                "region_name": AWS_S3_REGION_NAME,
                "querystring_auth": AWS_QUERYSTRING_AUTH,
                "file_overwrite": AWS_S3_FILE_OVERWRITE,
                "location": "media",  # Dossier pour les fichiers media
            },
        },
        "staticfiles": {
            "BACKEND": "storages.backends.s3boto3.S3StaticStorage",
            "OPTIONS": {
                "access_key": AWS_ACCESS_KEY_ID,
                "secret_key": AWS_SECRET_ACCESS_KEY,
                "bucket_name": AWS_STORAGE_BUCKET_NAME,
                "endpoint_url": AWS_S3_ENDPOINT_URL,
                "region_name": AWS_S3_REGION_NAME,
                "querystring_auth": AWS_QUERYSTRING_AUTH,
                "file_overwrite": AWS_S3_FILE_OVERWRITE,
                "location": "static",  # Dossier pour les fichiers statiques
            },
        },
    }

    # URLs pour les fichiers statiques et media via S3
    STATIC_URL = f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/static/"
    MEDIA_URL = f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/media/"

else :
    STATIC_URL = '/static/'
    MEDIA_URL = '/media/'
    STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
    MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
    STORAGES = {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }

    # ========================
    # 🔐 Sécurité & Authentification
    # ========================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'fr-Fr'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# ========================
# 🌐 CORS
# ========================
CORS_ALLOWED_ORIGINS = [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
    'http://192.168.11.192:8000',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://192.168.11.192:3000',
    'https://k53bcm99-8000.uks1.devtunnels.ms',
    'https://ig8s484og884kw0o04w80g4c.92.118.56.22.sslip.io'
]

CORS_ALLOW_CREDENTIALS = True

# Headers CORS autorisés
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

# Méthodes HTTP autorisées
CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

SITE_ID = 1
AUTH_USER_MODEL = 'Users.CustomUser'

# ========================
# 💳 Configuration LigdiCash
# ========================
LIGDICASH_API_KEY = os.environ.get('LIGDICASH_API_KEY', '')
LIGDICASH_API_TOKEN = os.environ.get('LIGDICASH_API_TOKEN', '')
LIGDICASH_SERVICE_NAME = os.environ.get('LIGDICASH_SERVICE_NAME', 'E-Commerce Store')
LIGDICASH_WEBSITE_URL = os.environ.get('LIGDICASH_WEBSITE_URL', 'http://localhost:8000')
LIGDICASH_RETURN_URL = os.environ.get('LIGDICASH_RETURN_URL', 'http://localhost:8000/management/?payment=success')
LIGDICASH_CANCEL_URL = os.environ.get('LIGDICASH_CANCEL_URL', 'http://localhost:8000/management/?payment=cancel')

# ========================
# 🔒 Sécurité conditionnelle (DEBUG vs PROD)
# ========================
if DEBUG:
    SECURE_SSL_REDIRECT = False
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
else:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')



SILENCED_SYSTEM_CHECKS = ['staticfiles.W004']

# Configuration du logging pour voir tous les logs dans la console
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'payment': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}