import base64

from django.core.files.base import ContentFile
from djoser.serializers import UserSerializer
from rest_framework import serializers

from recipes.models import (Favorite, Ingredient, MIN_AMOUNT, MIN_COOKING_TIME,
                            Recipe, RecipeIngredient, ShoppingCart,
                            Subscription, Tag, User)


class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class Base64ImageField(serializers.ImageField):
    def to_internal_value(self, data):
        if isinstance(data, str) and data.startswith('data:image'):
            format, imgstr = data.split(';base64,')
            ext = format.split('/')[-1]
            data = ContentFile(base64.b64decode(imgstr), name='temp.' + ext)
        return super().to_internal_value(data)


class UserSerializer(UserSerializer):
    is_subscribed = serializers.SerializerMethodField()

    class Meta(UserSerializer.Meta):
        fields = [*UserSerializer.Meta.fields, 'is_subscribed']

    def get_is_subscribed(self, user):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return Subscription.objects.filter(
            user=request.user, author=user
        ).exists()


class SubscriptionUserSerializer(UserSerializer):
    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.IntegerField(
        source='recipes.count', read_only=True
    )

    class Meta(UserSerializer.Meta):
        fields = [*UserSerializer.Meta.fields, 'recipes', 'recipes_count']

    def get_recipes(self, obj):
        recipes = obj.recipes.all()
        recipes_limit = self.context['request'].query_params.get(
            'recipes_limit'
        )
        if recipes_limit:
            try:
                recipes_limit = int(recipes_limit)
            except ValueError:
                raise serializers.ValidationError(
                    'Убедитесь, что значение параметра – число!'
                )
            if recipes_limit <= 0:
                raise serializers.ValidationError(
                    'Убедитесь, что значение параметра больше или равно 1!'
                )
        recipes = recipes[:recipes_limit]
        return RecipeShortSerializer(
            recipes, many=True, context=self.context
        ).data


class AvatarSerializer(serializers.ModelSerializer):
    avatar = Base64ImageField()

    class Meta:
        model = User
        fields = ('avatar',)


class RecipeIngredientSerializer(serializers.ModelSerializer):
    id = serializers.ReadOnlyField(source='ingredient.id')
    name = serializers.ReadOnlyField(source='ingredient.name')
    measurement_unit = serializers.ReadOnlyField(
        source='ingredient.measurement_unit'
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')
        read_only_fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeIngredientWriteSerializer(serializers.Serializer):
    id = serializers.PrimaryKeyRelatedField(
        queryset=Ingredient.objects.all()
    )
    amount = serializers.IntegerField(min_value=MIN_AMOUNT)


class RecipeGetSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    tags = TagSerializer(read_only=True, many=True)
    ingredients = RecipeIngredientSerializer(
        read_only=True, many=True, source='recipes_ingredients')
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = (
            'id', 'name', 'text', 'image', 'cooking_time', 'tags',
            'ingredients', 'author', 'is_favorited', 'is_in_shopping_cart'
        )
        read_only_fields = (
            'id', 'name', 'text', 'image', 'cooking_time', 'tags',
            'ingredients', 'author', 'is_favorited', 'is_in_shopping_cart'
        )

    def recipe_in_lists(self, recipe, model):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return model.objects.filter(
            user=request.user, recipe=recipe
        ).exists()

    def get_is_favorited(self, recipe):
        return self.recipe_in_lists(recipe, Favorite)

    def get_is_in_shopping_cart(self, recipe):
        return self.recipe_in_lists(recipe, ShoppingCart)


class RecipeWriteSerializer(serializers.ModelSerializer):
    image = Base64ImageField()
    cooking_time = serializers.IntegerField(min_value=MIN_COOKING_TIME)
    tags = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(), many=True, allow_empty=False
    )
    ingredients = RecipeIngredientWriteSerializer(
        required=True, many=True, allow_empty=False)

    class Meta:
        model = Recipe
        fields = (
            'name', 'text', 'image', 'cooking_time', 'ingredients', 'tags'
        )

    def validate(self, attrs):
        request = self.context['request']
        if request.method == 'PATCH':
            if 'ingredients' not in self.initial_data:
                raise serializers.ValidationError(
                    'Поле ingredients обязательно для заполнения!'
                )
            elif 'tags' not in self.initial_data:
                raise serializers.ValidationError(
                    'Поле tags обязательно для заполнения!'
                )
        return attrs

    def validate_duplicates(self, items):
        item_ids = [
            item.get('id') if isinstance(item, dict) else item.id
            for item in items
        ]
        duplicates = {
            item_id for item_id in item_ids
            if item_ids.count(item_id) > 1
        }
        if duplicates:
            raise serializers.ValidationError(
                f'Дублируются {duplicates}\n'
                'Пожалуйста, избавьтесь от повторов в поле!'
            )
        return items

    def validate_ingredients(self, ingredients):
        return self.validate_duplicates(ingredients)

    def validate_tags(self, tags):
        return self.validate_duplicates(tags)

    def create_recipes_ingredients(self, recipe, ingredients):
        RecipeIngredient.objects.bulk_create([
            RecipeIngredient(
                recipe=recipe,
                ingredient=ingredient['id'],
                amount=ingredient['amount']
            )
            for ingredient in ingredients
        ])

    def create(self, validated_data):
        ingredients = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')
        recipe = super().create(validated_data)
        recipe.tags.set(tags)
        self.create_recipes_ingredients(recipe, ingredients)
        return recipe

    def update(self, instance, validated_data):
        ingredients = validated_data.pop('ingredients')
        tags = validated_data.pop('tags')
        instance.tags.set(tags)
        instance.recipes_ingredients.all().delete()
        self.create_recipes_ingredients(instance, ingredients)
        return super().update(instance, validated_data)

    def to_representation(self, instance):
        return RecipeGetSerializer(
            instance, context=self.context
        ).data


class RecipeShortSerializer(serializers.ModelSerializer):

    class Meta:
        model = Recipe
        fields = ('id', 'name', 'image', 'cooking_time')
        read_only_fields = ('id', 'name', 'image', 'cooking_time')
