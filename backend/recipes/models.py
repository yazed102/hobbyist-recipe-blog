from django.db import models


# Users table
class Users(models.Model):

    user_id = models.AutoField(primary_key=True)

    username = models.CharField(unique=True, max_length=50)

    useremail = models.CharField(unique=True, max_length=150)

    userpass = models.CharField(max_length=255)

    fullname = models.CharField(
        max_length=100, blank=True, null=True
    )

    bio = models.CharField(
        max_length=500, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = 'Users'


# Categories table
class Categories(models.Model):

    category_id = models.IntegerField(primary_key=True)

    name = models.CharField(unique=True, max_length=100)

    description = models.CharField(
        max_length=500, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = 'Categories'


# Recipes table
class Recipes(models.Model):

    recipe_id = models.AutoField(primary_key=True)

    useruser = models.ForeignKey(Users, models.DO_NOTHING)

    categoriescategory = models.ForeignKey(
        Categories, models.DO_NOTHING
    )

    title = models.CharField(max_length=150)

    description = models.CharField(
        max_length=500, blank=True, null=True
    )

    preptime = models.IntegerField()

    cooktime = models.IntegerField(blank=True, null=True)

    servings = models.IntegerField(blank=True, null=True)

    imageurl = models.CharField(
        max_length=255, blank=True, null=True
    )

    created_at = models.DateField(blank=True, null=True)

    instructions = models.TextField(blank=True, null=True)

    difficulty = models.CharField(
        max_length=20, blank=True, null=True
    )

    cuisine = models.CharField(
        max_length=50, blank=True, null=True
    )

    image_path = models.CharField(
        max_length=255, blank=True, null=True
    )

    class Meta:
        managed = False
        db_table = 'Recipes'


# Ingredients table
class Ingredients(models.Model):

    ingredient_id = models.AutoField(primary_key=True)

    name = models.CharField(unique=True, max_length=100)

    description = models.CharField(
        max_length=500, blank=True, null=True
    )

    ing_category = models.CharField(max_length=50)

    class Meta:
        managed = False
        db_table = 'Ingredients'


# RecipeIngredients junction table
class Recipeingredients(models.Model):

    id = models.AutoField(primary_key=True)

    recipesrecipe = models.ForeignKey(
        Recipes, models.DO_NOTHING
    )

    ingredientsingredient = models.ForeignKey(
        Ingredients, models.DO_NOTHING
    )

    quantity = models.CharField(max_length=50)

    unit = models.CharField(max_length=50)

    class Meta:
        managed = False
        db_table = 'RecipeIngredients'

        unique_together = (
            ('recipesrecipe', 'ingredientsingredient'),
        )