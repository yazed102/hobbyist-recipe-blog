
import uuid
import logging

from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.db.models import Q, Count, Case, When, Value, CharField
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.core.files.storage import default_storage
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme

from .models import (
    Recipes,
    Recipeingredients,
    Categories,
    Users,
    Ingredients
)

from .forms import RecipeForm


logger = logging.getLogger(__name__)


# FEATURE D: Automatic difficulty
def calculate_difficulty(prep_time):
    if prep_time <= 15:
        return "Easy"
    elif prep_time <= 30:
        return "Medium"
    else:
        return "Hard"


# Check submitted ingredients
def parse_ingredients(text):
    ingredients = []
    used_names = set()

    for line_number, line in enumerate(text.strip().splitlines(), start=1):
        if not line.strip():
            continue

        parts = line.split("|")

        if len(parts) != 3:
            raise ValueError(
                f"Ingredient line {line_number}: "
                "use quantity | unit | ingredient name."
            )

        quantity = parts[0].strip()
        unit = parts[1].strip()
        name = parts[2].strip()

        if not quantity or not unit or not name:
            raise ValueError(
                f"Ingredient line {line_number}: "
                "quantity, unit, and name are required."
            )

        if len(quantity) > 50 or len(unit) > 50 or len(name) > 100:
            raise ValueError(
                f"Ingredient line {line_number} is too long."
            )

        if name.lower() in used_names:
            raise ValueError(
                f"Ingredient '{name}' is listed more than once."
            )

        used_names.add(name.lower())

        ingredients.append({
            "quantity": quantity,
            "unit": unit,
            "name": name
        })

    if not ingredients:
        raise ValueError("Please enter at least one ingredient.")

    return ingredients


# FEATURE C: Get recipe bookmarks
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


# Recipe Catalog
def recipe_feed(request):
    recipes = Recipes.objects.all().order_by("recipe_id")

    recipes = recipes.annotate(
        calculated_difficulty=Case(
            When(preptime__lte=15, then=Value("Easy")),
            When(preptime__lte=30, then=Value("Medium")),
            default=Value("Hard"),
            output_field=CharField()
        )
    )

    categories = Categories.objects.all().order_by("category_id")

    search_query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    max_time = request.GET.get("max_time", "")

    selected_category = None
    selected_max_time = ""

    if search_query:
        recipes = recipes.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if category_id.isdigit():
        selected_category = int(category_id)

        recipes = recipes.filter(
            categoriescategory_id=selected_category
        )

    if max_time in ["15", "30", "60"]:
        selected_max_time = max_time

        recipes = recipes.filter(
            preptime__lte=int(max_time)
        )

    return render(request, "recipes/feed.html", {
        "recipes": recipes,
        "categories": categories,
        "search_query": search_query,
        "selected_category": selected_category,
        "selected_max_time": selected_max_time,
        "bookmarked_recipe_ids": get_bookmark_ids(request)
    })


# Recipe Details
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

    difficulty = calculate_difficulty(recipe.preptime)

    return render(request, "recipes/detail.html", {
        "recipe": recipe,
        "ingredients": ingredients,
        "instructions": instructions,
        "image_url": image_url,
        "difficulty": difficulty,
        "is_bookmarked": recipe.recipe_id in get_bookmark_ids(request)
    })


# FEATURE B: Top 5 Most Used Ingredients
@staff_member_required
def ingredient_analytics(request):
    top_ingredients = (
        Recipeingredients.objects
        .values("ingredientsingredient__name")
        .annotate(
            usage_count=Count("recipesrecipe", distinct=True)
        )
        .order_by(
            "-usage_count",
            "ingredientsingredient__name"
        )[:5]
    )

    total_recipes = Recipes.objects.count()
    total_ingredients = Ingredients.objects.count()
    total_uses = Recipeingredients.objects.count()

    max_count = 0

    if top_ingredients:
        max_count = top_ingredients[0]["usage_count"]

    return render(request, "recipes/analytics.html", {
        "top_ingredients": top_ingredients,
        "total_recipes": total_recipes,
        "total_ingredients": total_ingredients,
        "total_uses": total_uses,
        "max_count": max_count
    })


# FEATURE C: Bookmark collection
def recipe_bookmarks(request):
    saved_ids = get_bookmark_ids(request)

    recipes = (
        Recipes.objects
        .filter(recipe_id__in=saved_ids)
        .annotate(
            calculated_difficulty=Case(
                When(preptime__lte=15, then=Value("Easy")),
                When(preptime__lte=30, then=Value("Medium")),
                default=Value("Hard"),
                output_field=CharField()
            )
        )
        .order_by("recipe_id")
    )

    return render(request, "recipes/bookmarks.html", {
        "recipes": recipes,
        "bookmarked_recipe_ids": saved_ids
    })


# FEATURE C: Save or remove bookmark
@require_POST
def toggle_bookmark(request, recipe_id):
    get_object_or_404(Recipes, recipe_id=recipe_id)

    saved_ids = get_bookmark_ids(request)

    if recipe_id in saved_ids:
        saved_ids.remove(recipe_id)
    else:
        saved_ids.append(recipe_id)

    request.session["bookmarked_recipe_ids"] = saved_ids

    next_page = request.POST.get("next", "")

    if next_page and url_has_allowed_host_and_scheme(
        url=next_page,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        return redirect(next_page)

    return redirect("recipe_bookmarks")


# STEP 35.5: Improved Recipe Submission
def recipe_submit(request):
    categories = Categories.objects.all().order_by("category_id")

    if request.method == "POST":
        form = RecipeForm(request.POST, request.FILES)

        if form.is_valid():
            data = form.cleaned_data

            # Check ingredient format before saving anything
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

                        # Create a guest chef
                        unique_id = uuid.uuid4().hex

                        author = Users.objects.create(
                            username=f"chef_{unique_id[:12]}",
                            useremail=f"{unique_id}@example.invalid",
                            userpass=make_password(None),
                            fullname=data["author_name"]
                        )

                        # Automatic difficulty rating
                        difficulty = calculate_difficulty(
                            data["prep_time"]
                        )

                        # Create recipe
                        recipe = Recipes.objects.create(
                            useruser=author,
                            categoriescategory=data["category"],
                            title=data["title"],
                            description=data["description"],
                            preptime=data["prep_time"],
                            cooktime=data["cook_time"],
                            servings=data["servings"],
                            difficulty=difficulty,
                            cuisine=data["cuisine"],
                            instructions=data["instructions"]
                        )

                        # Create recipe ingredient relationships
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

                        # Optional image
                        image = data.get("recipe_image")

                        if image:
                            extension = image.name.rsplit(
                                ".", 1
                            )[-1].lower()

                            if extension not in (
                                "jpg", "jpeg", "png", "gif", "webp"
                            ):
                                raise ValueError(
                                    "Please upload a JPG, PNG, GIF, "
                                    "or WebP image."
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
                            recipe.save(
                                update_fields=["image_path"]
                            )

                    # Show success on the recipe details page
                    messages.success(
                        request,
                        "Your recipe was submitted successfully!"
                    )

                    return redirect(
                        "recipe_detail",
                        recipe_id=recipe.recipe_id
                    )

                except Exception:
                    logger.exception("Recipe submission failed")

                    # Clean up image if the database transaction fails
                    if saved_image_path:
                        default_storage.delete(saved_image_path)

                    form.add_error(
                        None,
                        "The recipe could not be saved. "
                        "Please check your information and try again."
                    )

    else:
        form = RecipeForm()

    return render(request, "recipes/submit.html", {
        "categories": categories,
        "form": form
    })
