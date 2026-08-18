from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db.models import Sum
from django.http import Http404, FileResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django_filters.rest_framework import DjangoFilterBackend
from djoser.views import UserViewSet as DjoserUserViewSet
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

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


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = IngredientFilter
    pagination_class = None


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    pagination_class = None


class UserViewSet(DjoserUserViewSet):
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
            author_subscriptions__user=request.user
        )
        page = self.paginate_queryset(users)
        serializer = SubscriptionUserSerializer(
            page,
            many=True,
            context=self.get_serializer_context()
        )
        return self.get_paginated_response(serializer.data)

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
        _, created = Subscription.objects.get_or_create(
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

    def add_to_lists(self, model):
        recipe = self.get_object()
        _, created = model.objects.get_or_create(
            user=self.request.user,
            recipe=recipe
        )
        if not created:
            raise ValidationError(
                f'Рецепт {recipe.name} уже добавлен в '
                f'{model._meta.verbose_name}!'
            )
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
            recipe__shoppingcarts__user=self.request.user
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
        if not Recipe.objects.filter(id=pk).exists():
            raise Http404('Рецепта с {pk} id не существует.')
        short_link = request.build_absolute_uri(
            reverse('short-link', args=[pk])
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
        return self.add_to_lists(model=Favorite)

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
        return self.add_to_lists(model=ShoppingCart)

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
            ContentFile(shopping_cart.encode()),
            as_attachment=True,
            filename='shopping_cart.txt',
            content_type='text/plain'
        )
