import uuid
import logging

from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.db.models import Q, Count
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.core.files.storage import default_storage
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Recipes, Recipeingredients, Categories, Users, Ingredients
from .forms import RecipeForm


logger = logging.getLogger(__name__)


# FEATURE D: Automatic Difficulty
def calculate_difficulty(prep_time):
    if prep_time <= 15:
        return "Easy"
    elif prep_time <= 30:
        return "Medium"
    else:
        return "Hard"


# Validate submitted ingredients
def parse_ingredients(text):
    ingredients = []
    used_names = []

    for line in text.splitlines():

        if not line.strip():
            continue

        parts = line.split("|")

        if len(parts) != 3:
            raise ValueError(
                "Use quantity | unit | ingredient name."
            )

        quantity = parts[0].strip()
        unit = parts[1].strip()
        name = parts[2].strip()

        if not quantity or not unit or not name:
            raise ValueError(
                "Quantity, unit and ingredient name are required."
            )

        if len(quantity) > 50 or len(unit) > 50 or len(name) > 100:
            raise ValueError("An ingredient entry is too long.")

        if name.lower() in used_names:
            raise ValueError(
                f"Ingredient '{name}' is listed more than once."
            )

        used_names.append(name.lower())

        ingredients.append({
            "quantity": quantity,
            "unit": unit,
            "name": name
        })

    if not ingredients:
        raise ValueError("Please enter at least one ingredient.")

    return ingredients


# FEATURE C: Retrieve saved bookmarks
def get_bookmark_ids(request):

    saved_ids = request.session.get("bookmarked_recipe_ids", [])

    if not isinstance(saved_ids, list):
        return []

    valid_ids = []

    for recipe_id in saved_ids:
        if type(recipe_id) is int and recipe_id > 0:
            if recipe_id not in valid_ids:
                valid_ids.append(recipe_id)

    return valid_ids


# FEATURE A: Search and Filtering
def recipe_feed(request):

    recipes = Recipes.objects.all().order_by("recipe_id")
    categories = Categories.objects.all().order_by("category_id")

    search_query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    max_time = request.GET.get("max_time", "")

    selected_category = None
    selected_max_time = ""

    # Search by title or description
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
    if max_time in ["15", "30", "60"]:
        selected_max_time = max_time

        recipes = recipes.filter(
            preptime__lte=int(max_time)
        )

    # Calculate difficulty for each recipe
    for recipe in recipes:
        recipe.calculated_difficulty = calculate_difficulty(
            recipe.preptime
        )

    context = {
        "recipes": recipes,
        "categories": categories,
        "search_query": search_query,
        "selected_category": selected_category,
        "selected_max_time": selected_max_time,
        "bookmarked_recipe_ids": get_bookmark_ids(request)
    }

    return render(request, "recipes.html", context)


# Recipe Details
def recipe_detail(request, recipe_id):

    recipe = get_object_or_404(Recipes, recipe_id=recipe_id)

    ingredients = Recipeingredients.objects.filter(
        recipesrecipe=recipe
    )

    instructions = []

    # Retrieve instructions from the database
    if recipe.instructions:

        for step in recipe.instructions.splitlines():

            if step.strip():
                instructions.append(step.strip())

    # Default instructions for original recipes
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

    difficulty = calculate_difficulty(recipe.preptime)

    saved_ids = get_bookmark_ids(request)

    context = {
        "recipe": recipe,
        "ingredients": ingredients,
        "instructions": instructions,
        "image_url": image_url,
        "difficulty": difficulty,
        "is_bookmarked": recipe_id in saved_ids
    }

    return render(request, "recipe-detail.html", context)


# FEATURE B: Top 5 Most Used Ingredients
@staff_member_required
def ingredient_analytics(request):

    # Group ingredients by name and count their recipes
    top_ingredients = Recipeingredients.objects.values(
        "ingredientsingredient__name"
    ).annotate(
        usage_count=Count("recipesrecipe", distinct=True)
    ).order_by(
        "-usage_count",
        "ingredientsingredient__name"
    )[:5]

    # Count database records
    total_recipes = Recipes.objects.count()
    total_ingredients = Ingredients.objects.count()
    total_uses = Recipeingredients.objects.count()

    # Find the highest count for the chart
    max_count = 0

    if top_ingredients:
        max_count = top_ingredients[0]["usage_count"]

    context = {
        "top_ingredients": top_ingredients,
        "total_recipes": total_recipes,
        "total_ingredients": total_ingredients,
        "total_uses": total_uses,
        "max_count": max_count
    }

    return render(request, "analytics.html", context)


# FEATURE C: Bookmark Collection
def recipe_bookmarks(request):

    saved_ids = get_bookmark_ids(request)

    recipes = Recipes.objects.filter(
        recipe_id__in=saved_ids
    ).order_by("recipe_id")

    for recipe in recipes:
        recipe.calculated_difficulty = calculate_difficulty(
            recipe.preptime
        )

    context = {
        "recipes": recipes,
        "bookmarked_recipe_ids": saved_ids
    }

    return render(request, "bookmarks.html", context)


# FEATURE C: Save or Remove a Bookmark
@require_POST
def toggle_bookmark(request, recipe_id):

    get_object_or_404(Recipes, recipe_id=recipe_id)

    saved_ids = get_bookmark_ids(request)

    if recipe_id in saved_ids:
        saved_ids.remove(recipe_id)
    else:
        saved_ids.append(recipe_id)

    # Save the updated list in the session
    request.session["bookmarked_recipe_ids"] = saved_ids

    next_page = request.POST.get("next", "")

    # Only redirect to a safe address
    if next_page and url_has_allowed_host_and_scheme(
        url=next_page,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return redirect(next_page)

    return redirect("recipe_bookmarks")


# Share a Recipe
def recipe_submit(request):

    categories = Categories.objects.all().order_by("category_id")

    if request.method == "POST":

        form = RecipeForm(request.POST, request.FILES)

        if form.is_valid():

            data = form.cleaned_data

            try:
                ingredient_list = parse_ingredients(
                    data["ingredients"]
                )

            except ValueError as error:
                form.add_error("ingredients", str(error))

            else:

                saved_image_path = None

                try:

                    with transaction.atomic():

                        # Create a guest author
                        unique_id = uuid.uuid4().hex

                        author = Users.objects.create(
                            username=f"chef_{unique_id[:12]}",
                            useremail=f"{unique_id}@example.invalid",
                            userpass=make_password(None),
                            fullname=data["author_name"]
                        )

                        # Save the recipe
                        recipe = Recipes.objects.create(
                            useruser=author,
                            categoriescategory=data["category"],
                            title=data["title"],
                            description=data["description"],
                            preptime=data["prep_time"],
                            cooktime=data["cook_time"],
                            servings=data["servings"],
                            difficulty=calculate_difficulty(
                                data["prep_time"]
                            ),
                            cuisine=data["cuisine"],
                            instructions=data["instructions"]
                        )

                        # Save ingredients and their relationships
                        for item in ingredient_list:

                            ingredient = Ingredients.objects.filter(
                                name__iexact=item["name"]
                            ).first()

                            if ingredient is None:

                                ingredient = Ingredients.objects.create(
                                    name=item["name"],
                                    ing_category="Other"
                                )

                            Recipeingredients.objects.create(
                                recipesrecipe=recipe,
                                ingredientsingredient=ingredient,
                                quantity=item["quantity"],
                                unit=item["unit"]
                            )

                        # Save the optional recipe image
                        image = data.get("recipe_image")

                        if image:

                            extension = image.name.rsplit(
                                ".", 1
                            )[-1].lower()

                            if extension not in [
                                "jpg", "jpeg", "png", "gif", "webp"
                            ]:
                                raise ValueError(
                                    "Please upload a JPG, PNG, GIF, or WebP image."
                                )

                            filename = (
                                f"recipes/{recipe.recipe_id}_"
                                f"{uuid.uuid4().hex}.{extension}"
                            )

                            saved_image_path = default_storage.save(
                                filename, image
                            )

                            recipe.image_path = saved_image_path

                            recipe.save(
                                update_fields=["image_path"]
                            )

                except Exception:

                    logger.exception("Recipe submission failed")

                    if saved_image_path:
                        default_storage.delete(saved_image_path)

                    form.add_error(
                        None,
                        "The recipe could not be saved. "
                        "Please check your information and try again."
                    )

                else:

                    # Display confirmation and redirect
                    messages.success(
                        request,
                        "Your recipe was submitted successfully!"
                    )

                    return redirect(
                        "recipe_detail",
                        recipe_id=recipe.recipe_id
                    )

    else:

        form = RecipeForm()

    context = {
        "categories": categories,
        "form": form
    }

    return render(request, "submit.html", context)