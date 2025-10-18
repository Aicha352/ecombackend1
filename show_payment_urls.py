import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce.settings')
django.setup()

from django.urls import get_resolver
from django.urls.resolvers import URLPattern, URLResolver

def show_urls(urlpatterns, prefix=''):
    for pattern in urlpatterns:
        if isinstance(pattern, URLResolver):
            show_urls(pattern.url_patterns, prefix + str(pattern.pattern))
        elif isinstance(pattern, URLPattern):
            url = prefix + str(pattern.pattern)
            if 'payment' in url.lower():
                name = pattern.name if hasattr(pattern, 'name') else 'N/A'
                print(f"{url:60s} → {name}")

print("=" * 100)
print("📋 TOUTES LES URLS DE PAIEMENT")
print("=" * 100)
show_urls(get_resolver().url_patterns)
print("=" * 100)

