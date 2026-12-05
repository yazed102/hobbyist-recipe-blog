
from django.contrib import admin
from django.db import transaction

from .models import (
    Users,
    Categories,
    Recipes,
    Ingredients,
    Recipeingredients
)

from .views import calculate_difficulty


# Display ingredients inside each recipe
class RecipeIngredientInline(admin.TabularInline):
    model = Recipeingredients
    extra = 0
    autocomplete_fields = []


# Main recipe administration
@admin.register(Recipes)
class RecipeAdmin(admin.ModelAdmin):

    list_display = (
        "recipe_id",
        "title",
        "categoriescategory",
        "preptime",
        "difficulty",
        "useruser"
    )

    list_filter = (
        "categoriescategory",
        "difficulty"
    )

    search_fields = (
        "title",
        "description",
        "useruser__fullname"
    )

    ordering = ("-recipe_id",)

    readonly_fields = ("recipe_id",)

    inlines = [RecipeIngredientInline]

    fieldsets = (
        ("Recipe Information", {
            "fields": (
                "title",
                "description",
                "categoriescategory",
                "useruser",
                "cuisine"
            )
        }),

        ("Cooking Details", {
            "fields": (
                "preptime",
                "cooktime",
                "servings",
                "difficulty",
                "instructions"
            )
        }),

        ("Recipe Image", {
            "fields": (
                "image_path",
                "imageurl"
            )
        }),
    )

    # Automatically update difficulty when prep time changes
    def save_model(self, request, obj, form, change):
        obj.difficulty = calculate_difficulty(obj.preptime)
        super().save_model(request, obj, form, change)

    # Delete ingredient relationships before deleting a recipe
    def delete_model(self, request, obj):
        with transaction.atomic():
            Recipeingredients.objects.filter(
                recipesrecipe=obj
            ).delete()

            obj.delete()

    # Support deleting multiple selected recipes
    def delete_queryset(self, request, queryset):
        with transaction.atomic():

            Recipeingredients.objects.filter(
                recipesrecipe__in=queryset
            ).delete()

            queryset.delete()


# Ingredient administration
@admin.register(Ingredients)
class IngredientAdmin(admin.ModelAdmin):

    list_display = (
        "ingredient_id",
        "name",
        "ing_category"
    )

    search_fields = ("name",)

    ordering = ("name",)


# Category administration
@admin.register(Categories)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "category_id",
        "name"
    )

    search_fields = ("name",)

    # Protect categories that recipes depend on
    def has_delete_permission(self, request, obj=None):
        return False


# Recipe author administration
@admin.register(Users)
class RecipeUserAdmin(admin.ModelAdmin):

    list_display = (
        "user_id",
        "username",
        "fullname",
        "useremail"
    )

    search_fields = (
        "username",
        "fullname",
        "useremail"
    )

    # Protect authors that recipes depend on
    def has_delete_permission(self, request, obj=None):
        return False
