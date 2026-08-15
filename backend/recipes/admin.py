from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.safestring import mark_safe

from recipes.models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                            ShoppingCart, Subscription, Tag, User)


class CountRelatedMixin:

    def get_related_count(self, model_obj, related_name):
        return getattr(model_obj, related_name).count()


@admin.register(User)
class UserAdmin(UserAdmin, CountRelatedMixin):
    list_display = ['id', 'full_name', 'username', 'email',
                    'avatar', 'recipes_count', 'subscribers_count',
                    'subscriptions_count']
    search_fields = ['username', 'email']

    @admin.display(description='Рецепты')
    def recipes_count(self, user):
        return self.get_related_count(user, 'recipes')

    @admin.display(description='Количество подписчиков')
    def subscribers_count(self, user):
        return self.get_related_count(user, 'author_subscriptions')

    @admin.display(description='Подписки')
    def subscriptions_count(self, user):
        return self.get_related_count(user, 'subscriptions')

    @admin.display(description='ФИО')
    def full_name(self, user):
        return f'{user.last_name} {user.first_name}'

    def avatar(self, user):
        if user.avatar is None:
            return '–'
        return mark_safe(
            f'<img src="{user.image.url}" width="150" heigth="150"'
        )


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin, CountRelatedMixin):
    list_display = ['id', 'name', 'measurement_unit', 'recipes_count']
    search_fields = ['name', 'measurement_unit']
    list_filter = ['measurement_unit']

    @admin.display(description='Рецепты')
    def recipes_count(self, ingredient):
        return self.get_related_count(ingredient, 'recipes_ingredients')


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin, CountRelatedMixin):
    list_display = [
        'id', 'name', 'cooking_time', 'author', 'favorites_count',
        'display_ingredients', 'display_tags', 'image'
    ]
    list_select_related = ['author']
    search_fields = ['name', 'author__username', 'tags__name',
                     'recipes_ingredients__ingredient__name']
    list_filter = ['tags', 'author']

    @admin.display(description='Избранное')
    def favorites_count(self, recipe):
        return self.get_related_count(recipe, 'favorite_set')

    @admin.display(description='Продукты')
    def display_ingredients(self, recipe):
        ingredients = recipe.recipes_ingredients.all()
        return mark_safe(
            '<br>'.join(
                f'{ingredient.ingredient.name} – '
                f'{ingredient.amount} {ingredient.ingredient.measurement_unit}'
                for ingredient in ingredients
            )
        )

    @admin.display(description='Тэги')
    def display_tags(self, recipe):
        return '\n'.join(tag.name for tag in recipe.tags.all())

    def image(self, recipe):
        return mark_safe(
            f'<img src="{recipe.image.url}" width="150" height="150"'
        )


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin, CountRelatedMixin):
    list_display = ['id', 'name', 'slug', 'recipes_count']
    search_fields = ['name', 'slug']

    @admin.display(description='Рецепты')
    def recipes_count(self, tag):
        return self.get_related_count(tag, 'recipes')


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipe', 'ingredient', 'amount']
    list_select_related = ['recipe', 'ingredient']
    search_fields = ['recipe__name', 'ingredient__name']


@admin.register(Favorite, ShoppingCart)
class FavoriteAndShoppingCartAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipe', 'user']
    list_select_related = ['recipe', 'user']
    search_fields = ['recipe__name', 'user__username']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'author']
    list_select_related = ['user', 'author']
    search_fields = ['user__username', 'author__username']
