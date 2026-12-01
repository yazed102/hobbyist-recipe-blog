
from django import forms
from .models import Categories


class RecipeForm(forms.Form):

    title = forms.CharField(max_length=150)

    category = forms.ModelChoiceField(
        queryset=Categories.objects.all()
    )

    prep_time = forms.IntegerField(min_value=1)

    cook_time = forms.IntegerField(min_value=1)

    author_name = forms.CharField(max_length=100)

    servings = forms.IntegerField(min_value=1)

    difficulty = forms.ChoiceField(choices=[
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard')
    ])

    cuisine = forms.ChoiceField(choices=[
        ('american', 'American'),
        ('italian', 'Italian'),
        ('asian', 'Asian'),
        ('middle-eastern', 'Middle Eastern'),
        ('other', 'Other')
    ])

    description = forms.CharField(max_length=500)

    ingredients = forms.CharField()

    instructions = forms.CharField()

    recipe_image = forms.ImageField(required=False)
