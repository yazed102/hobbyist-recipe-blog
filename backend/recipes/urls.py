
from django.urls import path
from . import views

urlpatterns = [
    path('', views.recipe_feed, name='recipe_feed'),
]
