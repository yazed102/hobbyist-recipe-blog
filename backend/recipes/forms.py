from django import forms
from .models import Categories


class RecipeForm(forms.Form):

    # Basic recipe information
    title = forms.CharField(max_length=150)

    category = forms.ModelChoiceField(
        queryset=Categories.objects.all()
    )

    # Recipe times
    prep_time = forms.IntegerField(min_value=1)

    cook_time = forms.IntegerField(min_value=1)

    # Author and servings
    author_name = forms.CharField(max_length=100)

    servings = forms.IntegerField(min_value=1)

    # Cuisine choices
    cuisine = forms.ChoiceField(choices=[
        ('american', 'American'),
        ('italian', 'Italian'),
        ('asian', 'Asian'),
        ('middle-eastern', 'Middle Eastern'),
        ('other', 'Other')
    ])

    # Recipe content
    description = forms.CharField(max_length=500)

    ingredients = forms.CharField()

    instructions = forms.CharField()

    # Optional image upload
    recipe_image = forms.ImageField(required=False)