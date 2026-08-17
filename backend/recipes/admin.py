from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.safestring import mark_safe

from recipes.models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                            ShoppingCart, Subscription, Tag, User)


class BaseRecipesCountAdmin:
    list_display = ['recipes_count']

    @admin.display(description='Рецепты')
    def recipes_count(self, model):
        return model.recipes.count()


@admin.register(User)
class UserAdmin(BaseRecipesCountAdmin, UserAdmin):
    list_display = [*BaseRecipesCountAdmin.list_display, 'id', 'full_name',
                    'username', 'email', 'avatar', 'subscribers_count',
                    'subscriptions_count']
    search_fields = ['username', 'email']

    @admin.display(description='Подписчики')
    def subscribers_count(self, user):
        return user.author_subscriptions.count()

    @admin.display(description='Подписки')
    def subscriptions_count(self, user):
        return user.subscriptions.count()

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
class IngredientAdmin(BaseRecipesCountAdmin, admin.ModelAdmin):
    list_display = [*BaseRecipesCountAdmin.list_display,
                    'id', 'name', 'measurement_unit']
    search_fields = ['name', 'measurement_unit']
    list_filter = ['measurement_unit']

    @admin.display(description='Рецепты')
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

    @admin.display(description='Избранное')
    def favorites_count(self, recipe):
        return recipe.favorites.count()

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
        return mark_safe(
            '<br>'.join(tag.name for tag in recipe.tags.all())
        )

    def image(self, recipe):
        return mark_safe(
            f'<img src="{recipe.image.url}" width="150" height="150"'
        )


@admin.register(Tag)
class TagAdmin(BaseRecipesCountAdmin, admin.ModelAdmin):
    list_display = [*BaseRecipesCountAdmin.list_display, 'id', 'name', 'slug']
    search_fields = ['name', 'slug']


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
