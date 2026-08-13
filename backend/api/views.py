from io import BytesIO

from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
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
from api.utils import create_shopping_cart
from recipes.models import (Favorite, Ingredient, Recipe, RecipeIngredient,
                            ShoppingCart, Subscription, Tag)

User = get_user_model()
sqids = Sqids(min_length=3)


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = IngredientFilter


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class UserViewSet(UserViewSet):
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
        if request.method == 'DELETE':
            request.user.avatar.delete(save=False)
            request.user.avatar = None
            request.user.save()
            return Response(status=status.HTTP_204_NO_CONTENT)
        serializer = AvatarSerializer(
            request.user,
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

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
        if request.method == 'DELETE':
            subscription = get_object_or_404(
                Subscription, user=request.user, author_id=id)
            subscription.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        author = get_object_or_404(User, id=id)
        if author == request.user:
            raise ValidationError('Нельзя подписаться на самого себя!')
        subscription, created = Subscription.objects.get_or_create(
            user=request.user, author=author
        )
        if not created:
            raise ValidationError(
                f'Вы уже подписаны на пользователя {author.username}!'
            )
        serializer = SubscriptionUserSerializer(
            author, context=self.get_serializer_context()
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)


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

    def add_to_lists(self, recipe, model, list_name):
        created = model.objects.get_or_create(
            user=self.request.user,
            recipe=recipe
        )
        if not created:
            raise ValidationError(f'Рецепт уже добавлен в {list_name}!')
        return Response(
            RecipeShortSerializer(
                recipe, context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED
        )

    def remove_from_lists(self, model):
        get_object_or_404(
            model, user=self.request.user, recipe_id=self.kwargs['pk']
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get_ingredients_from_shopping_cart(self):
        return (RecipeIngredient.objects.filter(
            recipe__shoppingcart_set__user=self.request.user
        ).values(
            'ingredient__name', 'ingredient__measurement_unit'
        ).annotate(
            amount=Sum('amount')
        ).order_by('ingredient__name')
        )

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(
        detail=True,
        methods=['get'],
        url_path='get-link'
    )
    def get_link(self, request, pk=None):
        recipe = get_object_or_404(Recipe, id=pk)
        short_id = sqids.encode([recipe.id])
        short_link = request.build_absolute_uri(
            reverse('short-link', args=[short_id])
        )
        return Response({'short-link': short_link})

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='favorite',
        permission_classes=[permissions.IsAuthenticated]
    )
    def favorite(self, request, pk=None):
        if request.method == 'DELETE':
            return self.remove_from_lists(
                model=Favorite
            )
        recipe = self.get_object()
        return self.add_to_lists(
            recipe=recipe,
            model=Favorite,
            list_name='избранное'
        )

    @action(
        detail=True,
        methods=['post', 'delete'],
        url_path='shopping_cart',
        permission_classes=[permissions.IsAuthenticated]
    )
    def shopping_cart(self, request, pk=None):
        if request.method == 'DELETE':
            return self.remove_from_lists(
                model=ShoppingCart
            )
        recipe = self.get_object()
        return self.add_to_lists(
            recipe=recipe,
            model=ShoppingCart,
            list_name='список покупок'
        )

    @action(
        detail=False,
        methods=['get'],
        url_path='download_shopping_cart',
        permission_classes=[permissions.IsAuthenticated]
    )
    def download_shopping_cart(self, request):
        ingredients = self.get_ingredients_from_shopping_cart()
        shopping_cart = create_shopping_cart(ingredients)
        return FileResponse(
            BytesIO(shopping_cart.encode()),
            as_attachment=True,
            filename='shopping_cart.txt',
            content_type='text/plain'
        )
