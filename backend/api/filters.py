from django.contrib.auth import get_user_model
from django_filters import (BooleanFilter, CharFilter, FilterSet,
                            ModelChoiceFilter, ModelMultipleChoiceFilter)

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
        field_name='tags__slug',
        to_field_name='slug',
        queryset=Tag.objects.all()
    )
    author = ModelChoiceFilter(
        field_name='author',
        queryset=User.objects.all()
    )
    is_favorited = BooleanFilter(method='filter_user_recipes')
    is_in_shopping_cart = BooleanFilter(method='filter_user_recipes')

    class Meta:
        model = Recipe
        fields = ['tags', 'author', 'is_favorited', 'is_in_shopping_cart']

    def filter_user_recipes(self, queryset, name, value):
        if not value or not self.request.user.is_authenticated:
            return queryset
        filters = {
            'is_favorited': 'favorites__user',
            'is_in_shopping_cart': 'shopping_carts__user'
        }
        return queryset.filter(**{filters[name]: self.request.user})
