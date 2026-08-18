from django.contrib.auth import get_user_model
from django_filters import (CharFilter, FilterSet, ModelChoiceFilter,
                            ModelMultipleChoiceFilter, NumberFilter)

from recipes.models import Ingredient, Recipe, Tag

User = get_user_model()


class IngredientFilter(FilterSet):
    name = CharFilter(
        field_name='name',
        lookup_expr='istartswith'
    )

    class Meta:
        model = Ingredient
        fields = ['name']


class RecipeFilter(FilterSet):
    tags = ModelMultipleChoiceFilter(
        field_name='tags__name',
        to_field_name='name',
        queryset=Tag.objects.all()
    )
    ingedients = ModelMultipleChoiceFilter(
        field_name='recipes_ingredients__ingredient__name',
        to_field_name='name',
        queryset=Ingredient.objects.all()
    )
    author = ModelChoiceFilter(
        field_name='author',
        queryset=User.objects.all()
    )
    is_favorited = NumberFilter(method='filter_user_recipes')
    is_in_shopping_cart = NumberFilter(method='filter_user_recipes')

    class Meta:
        model = Recipe
        fields = ['tags', 'author', 'is_favorited', 'is_in_shopping_cart']

    def filter_user_recipes(self, recipes, name, value):
        if value != 1 or not self.request.user.is_authenticated:
            return recipes
        filters = {
            'is_favorited': 'favorites__user',
            'is_in_shopping_cart': 'shoppingcarts__user'
        }
        return recipes.filter(**{filters[name]: self.request.user})
