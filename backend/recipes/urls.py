
from django.urls import path
from . import views

urlpatterns = [
    path('', views.recipe_feed, name='recipe_feed'),
    path('<int:recipe_id>/', views.recipe_detail, name='recipe_detail'),
    path('submit/', views.recipe_submit, name='recipe_submit'),
]
