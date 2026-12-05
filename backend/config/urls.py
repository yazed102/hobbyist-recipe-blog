
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render

from recipes.models import Recipes


def home(request):
    # Get recipes from PostgreSQL, newest first
    recipes = list(
        Recipes.objects.select_related(
            'categoriescategory',
            'useruser'
        ).order_by('-recipe_id')[:4]
    )

    # Newest recipe appears in the large featured section
    featured_recipe = recipes[0] if recipes else None

    # Next three recipes appear in Featured Recipes
    featured_recipes = recipes[1:4]

    context = {
        'featured_recipe': featured_recipe,
        'featured_recipes': featured_recipes,
    }

    return render(request, 'recipes/home.html', context)


urlpatterns = [
    path('', home, name='home'),

    path('admin/', admin.site.urls),

    path('recipes/', include('recipes.urls')),
]


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
