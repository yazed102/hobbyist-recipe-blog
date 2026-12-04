
import uuid

from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.db.models import Q, Count
from django.contrib.auth.hashers import make_password
from django.core.files.storage import default_storage

from .models import (
    Recipes,
    Recipeingredients,
    Categories,
    Users,
    Ingredients
)
from .forms import RecipeForm


# Check and separate ingredients
def parse_ingredients(text):
    ingredients = []
    used_names = set()

    for line in text.strip().splitlines():

        if not line.strip():
            continue

        parts = line.split("|")

        if len(parts) != 3:
            raise ValueError(
                "Use this format: quantity | unit | ingredient"
            )

        quantity = parts[0].strip()
        unit = parts[1].strip()
        name = parts[2].strip()

        if not quantity or not unit or not name:
            raise ValueError(
                "Quantity, unit, and ingredient name are required."
            )

        if len(quantity) > 50 or len(unit) > 50 or len(name) > 100:
            raise ValueError(
                "One of your ingredient entries is too long."
            )

        if name.lower() in used_names:
            raise ValueError(
                "Please enter each ingredient only once."
            )

        used_names.add(name.lower())

        ingredients.append({
            'quantity': quantity,
            'unit': unit,
            'name': name
        })

    if not ingredients:
        raise ValueError(
            "Please enter at least one ingredient."
        )

    return ingredients


# Recipe Catalog - Search and Filtering
def recipe_feed(request):

    recipes = Recipes.objects.all().order_by('recipe_id')

    categories = Categories.objects.all().order_by('category_id')

    search_query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    max_time = request.GET.get('max_time', '')

    selected_category = None
    selected_max_time = ''

    # Search by recipe name or description
    if search_query:
        recipes = recipes.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    # Filter by category
    if category_id.isdigit():

        selected_category = int(category_id)

        recipes = recipes.filter(
            categoriescategory_id=selected_category
        )

    # Filter by preparation time
    if max_time in ['15', '30', '60']:

        selected_max_time = max_time

        recipes = recipes.filter(
            preptime__lte=int(max_time)
        )

    return render(request, 'recipes/feed.html', {
        'recipes': recipes,
        'categories': categories,
        'search_query': search_query,
        'selected_category': selected_category,
        'selected_max_time': selected_max_time
    })


# Display one recipe
def recipe_detail(request, recipe_id):

    recipe = get_object_or_404(
        Recipes,
        recipe_id=recipe_id
    )

    ingredients = Recipeingredients.objects.filter(
        recipesrecipe=recipe
    )

    instructions = []

    if recipe.instructions:

        instructions = [
            step.strip()
            for step in recipe.instructions.splitlines()
            if step.strip()
        ]

    elif recipe_id == 1:
        instructions = [
            "Mix the flour, sugar, and baking powder.",
            "Add milk and eggs, then mix well.",
            "Heat a lightly greased pan.",
            "Pour the batter into the pan.",
            "Flip when bubbles appear.",
            "Serve warm."
        ]

    elif recipe_id == 2:
        instructions = [
            "Prepare the pizza dough.",
            "Spread tomato sauce over the dough.",
            "Add cheese and toppings.",
            "Bake until the crust is golden.",
            "Slice and serve."
        ]

    elif recipe_id == 3:
        instructions = [
            "Heat oil in a pan.",
            "Add garlic and vegetables.",
            "Add eggs and scramble.",
            "Mix in the cooked rice.",
            "Add soy sauce and seasonings.",
            "Cook briefly and serve."
        ]

    elif recipe_id == 4:
        instructions = [
            "Cook the pasta.",
            "Heat olive oil and garlic.",
            "Add chopped tomatoes.",
            "Season with salt and pepper.",
            "Mix in pasta and basil.",
            "Serve warm."
        ]

    image_url = None

    if recipe.image_path:
        image_url = default_storage.url(recipe.image_path)

    return render(request, 'recipes/detail.html', {
        'recipe': recipe,
        'ingredients': ingredients,
        'instructions': instructions,
        'image_url': image_url
    })


# Feature B - Top 5 Most Used Ingredients
def ingredient_analytics(request):

    # Count how many different recipes use each ingredient
    top_ingredients = (
        Recipeingredients.objects
        .values('ingredientsingredient__name')
        .annotate(
            usage_count=Count('recipesrecipe', distinct=True)
        )
        .order_by(
            '-usage_count',
            'ingredientsingredient__name'
        )[:5]
    )

    # Total recipes in the database
    total_recipes = Recipes.objects.count()

    # Total different ingredients
    total_ingredients = Ingredients.objects.count()

    # Total recipe-ingredient connections
    total_uses = Recipeingredients.objects.count()

    # Find the largest usage count for chart percentages
    max_count = 0

    if top_ingredients:
        max_count = top_ingredients[0]['usage_count']

    return render(request, 'recipes/analytics.html', {
        'top_ingredients': top_ingredients,
        'total_recipes': total_recipes,
        'total_ingredients': total_ingredients,
        'total_uses': total_uses,
        'max_count': max_count
    })


# Submit a new recipe
def recipe_submit(request):

    categories = Categories.objects.all().order_by('category_id')
    error = None

    if request.method == 'POST':

        form = RecipeForm(request.POST, request.FILES)

        if form.is_valid():

            data = form.cleaned_data

            try:
                ingredient_list = parse_ingredients(
                    data['ingredients']
                )

            except ValueError as e:
                error = str(e)

            else:

                saved_image_path = None

                try:
                    with transaction.atomic():

                        # Create a guest chef record
                        unique_id = uuid.uuid4().hex

                        author = Users.objects.create(
                            username=f"chef_{unique_id[:12]}",
                            useremail=f"{unique_id}@example.invalid",
                            userpass=make_password(None),
                            fullname=data['author_name']
                        )

                        # Save the recipe
                        recipe = Recipes.objects.create(
                            useruser=author,
                            categoriescategory=data['category'],
                            title=data['title'],
                            description=data['description'],
                            preptime=data['prep_time'],
                            cooktime=data['cook_time'],
                            servings=data['servings'],
                            difficulty=data['difficulty'],
                            cuisine=data['cuisine'],
                            instructions=data['instructions']
                        )

                        # Save the recipe ingredients
                        for item in ingredient_list:

                            ingredient = Ingredients.objects.filter(
                                name__iexact=item['name']
                            ).first()

                            if ingredient is None:

                                ingredient = Ingredients.objects.create(
                                    name=item['name'],
                                    ing_category="Other"
                                )

                            Recipeingredients.objects.create(
                                recipesrecipe=recipe,
                                ingredientsingredient=ingredient,
                                quantity=item['quantity'],
                                unit=item['unit']
                            )

                        # Save the uploaded recipe image
                        image = data.get('recipe_image')

                        if image:

                            extension = image.name.rsplit(".", 1)[-1].lower()

                            if extension not in (
                                'jpg', 'jpeg', 'png', 'gif', 'webp'
                            ):
                                raise ValueError(
                                    "Please upload a JPG, PNG, GIF, or WebP image."
                                )

                            filename = (
                                f"recipes/{recipe.recipe_id}_"
                                f"{uuid.uuid4().hex}.{extension}"
                            )

                            saved_image_path = default_storage.save(
                                filename,
                                image
                            )

                            recipe.image_path = saved_image_path
                            recipe.save(update_fields=['image_path'])

                    return redirect(
                        'recipe_detail',
                        recipe_id=recipe.recipe_id
                    )

                except Exception:

                    if saved_image_path:
                        default_storage.delete(saved_image_path)

                    error = (
                        "The recipe could not be saved. "
                        "Please check your information and try again."
                    )

        else:
            error = "Please check your recipe information."

    return render(request, 'recipes/submit.html', {
        'categories': categories,
        'error': error
    })
