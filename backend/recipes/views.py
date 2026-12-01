
from django.shortcuts import render
from .models import Recipes

def recipe_feed(request):
    recipes = Recipes.objects.all().order_by('recipe_id')

    return render(request, 'recipes/feed.html', {
        'recipes': recipes
    })
