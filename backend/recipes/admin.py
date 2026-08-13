from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.safestring import mark_safe

from recipes.models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                            ShoppingCart, Subscription, Tag, User)


@admin.register(User)
class UserAdmin(UserAdmin):
    list_display = ['id', 'first_name', 'last_name', 'username', 'email',
                    'avatar', 'recipes_count', 'subscribers_count',
                    'subscriptions_count']
    search_fields = ['username', 'email']

    @admin.display(description='Количество рецептов')
    def recipes_count(self, user):
        return user.recipes.count()

    @admin.display(description='Количество подписчиков')
    def subscribers_count(self, user):
        return user.subscribers.count()

    @admin.display(description='Количество подписок')
    def subscriptions_count(self, user):
        return user.subscriptions.count()

    def avatar(self, user):
        if user.avatar is None:
            return '–'
        return mark_safe(
            f'<img src="{user.image.url}" width="150" heigth="150"'
        )


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'measurement_unit', 'recipes_count']
    search_fields = ['name', 'measurement_unit']
    list_filter = ['measurement_unit']

    @admin.display(description='Количество рецептов')
    def recipes_count(self, ingredient):
        return ingredient.recipes_ingredients.count()


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'name', 'cooking_time', 'author', 'favorites_count',
        'display_ingredients', 'display_tags', 'image'
    ]
    list_select_related = ['author']
    search_fields = ['name', 'author__username', 'tags__name',
                     'recipes_ingredients__ingredient__name']
    list_filter = ['tags', 'author']

    @admin.display(description='Количество добавлений в избранное')
    def favorites_count(self, recipe):
        return recipe.favorite_set.count()

    @admin.display(description='Продукты в рецепте')
    def display_ingredients(self, recipe):
        ingredients = recipe.recipes_ingredients.all()
        return mark_safe(
            '<br>'.join(
                f'{ingredient.ingredient.name} – '
                f'{ingredient.amount} {ingredient.ingredient.measurement_unit}'
                for ingredient in ingredients
            )
        )

    @admin.display(description='Тэги рецепта')
    def display_tags(self, recipe):
        return ', '.join(tag.name for tag in recipe.tags.all())

    def image(self, recipe):
        return mark_safe(
            f'<img src="{recipe.image.url}" width="150" height="150"'
        )


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'slug']
    search_fields = ['name', 'slug']


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipe', 'ingredient', 'amount']
    list_select_related = ['recipe', 'ingredient']
    search_fields = ['recipe__name', 'ingredient__name']


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipe', 'user']
    list_select_related = ['recipe', 'user']
    search_fields = ['recipe__name', 'user__username']


@admin.register(ShoppingCart)
class ShoppingCartAdmin(admin.ModelAdmin):
    list_display = ['id', 'recipe', 'user']
    list_select_related = ['recipe', 'user']
    search_fields = ['recipe__name', 'user__username']


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'author']
    list_select_related = ['user', 'author']
    search_fields = ['user__username', 'author__username']
