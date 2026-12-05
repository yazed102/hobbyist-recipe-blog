
from types import SimpleNamespace

from django.test import SimpleTestCase, RequestFactory
from django.contrib.auth.models import AnonymousUser

from .views import (
    calculate_difficulty,
    parse_ingredients,
    get_bookmark_ids,
    ingredient_analytics
)


class DifficultyTests(SimpleTestCase):

    def test_easy_at_15_minutes(self):
        result = calculate_difficulty(15)
        self.assertEqual(result, "Easy")

    def test_medium_at_16_minutes(self):
        result = calculate_difficulty(16)
        self.assertEqual(result, "Medium")

    def test_medium_at_30_minutes(self):
        result = calculate_difficulty(30)
        self.assertEqual(result, "Medium")

    def test_hard_at_31_minutes(self):
        result = calculate_difficulty(31)
        self.assertEqual(result, "Hard")


class IngredientTests(SimpleTestCase):

    def test_valid_ingredients(self):
        ingredients = parse_ingredients(
            "2 | cups | Flour\n1 | teaspoon | Salt"
        )

        self.assertEqual(len(ingredients), 2)
        self.assertEqual(ingredients[0]["name"], "Flour")

    def test_wrong_ingredient_format(self):
        with self.assertRaises(ValueError):
            parse_ingredients("2 cups Flour")

    def test_empty_ingredients(self):
        with self.assertRaises(ValueError):
            parse_ingredients("")

    def test_duplicate_ingredients(self):
        with self.assertRaises(ValueError):
            parse_ingredients(
                "1 | cup | Flour\n2 | cups | flour"
            )

    def test_missing_quantity(self):
        with self.assertRaises(ValueError):
            parse_ingredients("| cup | Flour")


class BookmarkTests(SimpleTestCase):

    def test_empty_bookmarks(self):
        request = SimpleNamespace(session={})

        result = get_bookmark_ids(request)

        self.assertEqual(result, [])

    def test_duplicate_bookmark_ids(self):
        request = SimpleNamespace(session={
            "bookmarked_recipe_ids": [1, 1, 2]
        })

        result = get_bookmark_ids(request)

        self.assertEqual(result, [1, 2])


class AdminTests(SimpleTestCase):

    def test_analytics_requires_login(self):
        request = RequestFactory().get(
            "/recipes/analytics/"
        )

        request.user = AnonymousUser()

        response = ingredient_analytics(request)

        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)
