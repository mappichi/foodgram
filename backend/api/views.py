from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from djoser.views import UserViewSet
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from sqids import Sqids

from api.filters import IngredientFilter, RecipeFilter
from api.permissions import IsAuthorOrReadOnly
from api.serializers import (AvatarSerializer, IngredientSerializer,
                             RecipeGetSerializer, RecipeShortSerializer,
                             RecipeWriteSerializer, SubscriptionUserSerializer,
                             TagSerializer)
from recipes.models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                            ShoppingCart, Subscription, Tag)

User = get_user_model()
sqids = Sqids(min_length=3)

SHORT_LINK = '/s/{}/'
FAVORITE_ALREADY_EXISTS = ('Рецепт уже был добавлен в избранное!')
FAVORITE_DOESNT_EXISTS = ('Рецепт отсутствует в избранном!')
SHOPPING_CART_ALREADY_EXISTS = ('Рецепт уже был добавлен в список покупок!')
SHOPPING_CART_DOESNT_EXISTS = ('Рецепт отсутствует в списке попкупок!')


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = IngredientFilter


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class CustomUserViewSet(UserViewSet):
    def get_permissions(self):
        if self.action == 'me':
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    @action(
        detail=False,
        methods=['put', 'delete'],
        url_path='me/avatar',
        permission_classes=[permissions.IsAuthenticated]
    )
    def avatar(self, request):
        if request.method == 'PUT':
            serializer = AvatarSerializer(
                request.user,
                data=request.data,
                context={'request': request}
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        elif request.method == 'DELETE':
            request.user.avatar.delete(save=False)
            request.user.avatar = None
            request.user.save()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=['get'],
        url_path='subscriptions',
        permission_classes=[permissions.IsAuthenticated]
    )
    def subscriptions(self, request):
        users = User.objects.filter(
            subscribers__user=request.user
        )
        serializer = SubscriptionUserSerializer(
            users,
            many=True,
            context=self.get_serializer_context()
        )
        return Response(serializer.data)

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='subscribe',
        permission_classes=[permissions.IsAuthenticated]
    )
    def subscribe(self, request, id=None):
        author = get_object_or_404(User, id=id)
        if request.method == 'POST':
            if author == request.user:
                raise ValidationError('Нельзя подписаться на самого себя!')
            if Subscription.objects.filter(
                user=request.user,
                author=author
            ).exists():
                raise ValidationError(
                    'Вы уже подписаны на этого пользователя!'
                )
            Subscription.objects.create(
                user=request.user,
                author=author
            )
            serializer = SubscriptionUserSerializer(
                author, context=self.get_serializer_context()
            )
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        elif request.method == 'DELETE':
            subscription = get_object_or_404(
                Subscription, user=request.user, author=author)
            subscription.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)


class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.all()
    permission_classes = [
        permissions.IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly
    ]
    filter_backends = [DjangoFilterBackend]
    filterset_class = RecipeFilter
    http_method_names = ['get', 'post', 'patch', 'delete']

    def get_serializer_class(self):
        if self.request.method in permissions.SAFE_METHODS:
            return RecipeGetSerializer
        return RecipeWriteSerializer

    def get_recipe_response_data(self, recipe):
        return RecipeGetSerializer(
                recipe, context=self.get_serializer_context()
            ).data

    def add_to_lists(self, recipe, model, error_message):
        if model.objects.filter(
            user=self.request.user, recipe=recipe
        ).exists():
            raise ValidationError(error_message)
        return model.objects.create(user=self.request.user, recipe=recipe)

    def remove_from_lists(self, recipe, model, error_message):
        model_object = model.objects.filter(
            user=self.request.user, recipe=recipe
        )
        if not model_object.exists():
            raise ValidationError(error_message)
        return model_object.delete()

    def get_ingredients_from_shopping_cart(self):
        return (RecipeIngredient.objects.filter(
            recipe__shopping_carts__user=self.request.user
        ).values(
                'ingredient__name', 'ingredient__measurement_unit'
        ).annotate(
                amount=Sum('amount')
        )
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save(author=request.user)
        return Response(
            self.get_recipe_response_data(recipe),
            status=status.HTTP_201_CREATED
        )

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save()
        return Response(self.get_recipe_response_data(recipe))

    @action(
        detail=True,
        methods=['get'],
        url_path='get-link'
    )
    def get_link(self, request, pk=None):
        recipe = self.get_object()
        short_link = request.build_absolute_uri(
            SHORT_LINK.format(sqids.encode([recipe.id]))
        )
        return Response({'short-link': short_link})

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='favorite',
        permission_classes=[permissions.IsAuthenticated]
    )
    def favorite(self, request, pk=None):
        recipe = self.get_object()
        if request.method == 'POST':
            self.add_to_lists(
                recipe=recipe,
                model=Favorite,
                error_message=FAVORITE_ALREADY_EXISTS
            )
            return Response(
                RecipeShortSerializer(
                    recipe, context=self.get_serializer_context()
                ).data,
                status=status.HTTP_201_CREATED
            )
        elif request.method == 'DELETE':
            self.remove_from_lists(
                recipe=recipe,
                model=Favorite,
                error_message=FAVORITE_DOESNT_EXISTS
            )
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='shopping_cart',
        permission_classes=[permissions.IsAuthenticated]
    )
    def shopping_cart(self, request, pk=None):
        recipe = self.get_object()
        if request.method == 'POST':
            self.add_to_lists(
                recipe=recipe,
                model=ShoppingCart,
                error_message=SHOPPING_CART_ALREADY_EXISTS
            )
            return Response(
                RecipeShortSerializer(
                    recipe, context=self.get_serializer_context()
                ).data,
                status=status.HTTP_201_CREATED
            )
        elif request.method == 'DELETE':
            self.remove_from_lists(
                recipe=recipe,
                model=ShoppingCart,
                error_message=SHOPPING_CART_DOESNT_EXISTS
            )
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=['get'],
        url_path='download_shopping_cart',
        permission_classes=[permissions.IsAuthenticated]
    )
    def download_shopping_cart(self, request):
        ingredients = self.get_ingredients_from_shopping_cart()
        shopping_list = [
            *[
                (
                    f'{ingredient['ingredient__name']} – '
                    f'{ingredient['amount']} '
                    f'{ingredient['ingredient__measurement_unit']}'
                )
                for ingredient in ingredients
            ]
        ]
        shopping_list = '\n'.join(shopping_list)
        return HttpResponse(
            shopping_list,
            content_type='text/plain; charset=utf-8',
            headers={
                'Content-Disposition': 'attachment; filename=shopping_cart.txt'
            }
        )
