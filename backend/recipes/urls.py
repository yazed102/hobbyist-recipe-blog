
from django.urls import path
from . import views

urlpatterns = [
    path('', views.recipe_feed, name='recipe_feed'),

    path('submit/', views.recipe_submit, name='recipe_submit'),

    path('analytics/', views.ingredient_analytics, name='ingredient_analytics'),

    # Feature C - Recipe Bookmarks
    path('bookmarks/', views.recipe_bookmarks, name='recipe_bookmarks'),

    path(
        'bookmarks/toggle/<int:recipe_id>/',
        views.toggle_bookmark,
        name='toggle_bookmark'
    ),

    path('<int:recipe_id>/', views.recipe_detail, name='recipe_detail'),
]
