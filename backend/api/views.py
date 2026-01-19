from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404
from django.utils import timezone
from django.urls import reverse
from django.db.models import Sum
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.viewsets import ReadOnlyModelViewSet
from rest_framework.permissions import (AllowAny, IsAuthenticated,
                                        IsAuthenticatedOrReadOnly)
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from djoser.views import UserViewSet as DjoserUserViewSet
from recipes.models import (
    User, Subscription, Recipe, Ingredient,
    Favorite, ShoppingCart, RecipeIngredient
)
from .serializers import (
    UserSerializer, SetAvatarSerializer, UserWithRecipesSerializer,
    IngredientSerializer, RecipeReadSerializer, RecipeCreateUpdateSerializer,
    RecipeMinifiedSerializer
)
from .permissions import IsAuthorOrReadOnly
from .filters import IngredientFilter, RecipeFilter
from .pagination import PageLimitPagination


class UserViewSet(DjoserUserViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = (AllowAny,)
    pagination_class = PageLimitPagination

    @action(detail=False, methods=['get', 'patch'],
            permission_classes=[IsAuthenticated], url_path='me')
    def me(self, request, *args, **kwargs):
        return super().me(request, *args, **kwargs)

    @action(detail=True, methods=['post', 'delete'],
            permission_classes=[IsAuthenticated], url_path='subscribe')
    def subscribe(self, request, id=None):
        me = request.user

        if request.method == 'POST':
            author = get_object_or_404(User, id=id)

            if me.id == author.id:
                raise ValidationError({'error': 'Нельзя подписаться на себя'})

            _, created = Subscription.objects.get_or_create(
                follower=me, following=author)
            if not created:
                raise ValidationError(
                    {
                        'error':
                        f'Вы уже подписаны на пользователя "{author.username}"'
                    })

            return Response(
                UserWithRecipesSerializer(
                    author, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )

        if not User.objects.filter(id=id).exists():
            raise Http404(f'Пользователь с id={id} не найден')

        try:
            get_object_or_404(Subscription, follower=me,
                              following_id=id).delete()
        except Http404:
            raise ValidationError(
                {'error': f'Вы не подписаны на пользователя с id {id}'})

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'],
            permission_classes=[IsAuthenticated],
            url_path='subscriptions')
    def subscriptions(self, request):
        authors = (
            User.objects
            .filter(author_subscriptions__follower=request.user)
            .order_by('id')
            .distinct()
        )
        page = self.paginate_queryset(authors)
        serializer = UserWithRecipesSerializer(
            page, many=True, context={'request': request})
        return self.get_paginated_response(serializer.data)

    @action(detail=False, methods=['put', 'delete'],
            permission_classes=[IsAuthenticated], url_path='me/avatar')
    def avatar(self, request):
        user = request.user

        if request.method == 'PUT':
            serializer = SetAvatarSerializer(
                data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)
            user.avatar = serializer.validated_data['avatar']
            user.save()
            return Response(
                {'avatar': request.build_absolute_uri(user.avatar.url)},
                status=status.HTTP_200_OK
            )

        if not user.avatar:
            raise ValidationError({'error': 'Аватар отсутствует'})
        user.avatar.delete(save=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class IngredientViewSet(ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = (AllowAny,)
    pagination_class = None
    filter_backends = [DjangoFilterBackend]
    filterset_class = IngredientFilter


class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.all()
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly)
    filter_backends = [DjangoFilterBackend]
    filterset_class = RecipeFilter
    pagination_class = PageLimitPagination

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return RecipeCreateUpdateSerializer
        return RecipeReadSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def _add_relation(self, model, user, recipe):
        _, created = model.objects.get_or_create(user=user, recipe=recipe)
        if not created:
            raise ValidationError({
                'error':
                f'Рецепт {recipe.name} уже добавлен в '
                f'{model._meta.verbose_name}'
            })

    def _remove_relation(self, model, user, recipe_id):
        try:
            get_object_or_404(model, user=user, recipe_id=recipe_id).delete()
        except Http404:
            raise ValidationError(
                {
                    'error':
                    f'Рецепт не был добавлен в {model._meta.verbose_name}'
                }
            )

    def _relation_action(self, model, request, pk):
        if request.method == 'POST':
            recipe = get_object_or_404(Recipe, pk=pk)
            self._add_relation(model, request.user, recipe)
            return Response(
                RecipeMinifiedSerializer(
                    recipe, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )

        if not Recipe.objects.filter(pk=pk).exists():
            raise Http404(f'Рецепт с id={pk} не найден')
        self._remove_relation(model, request.user, pk)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post', 'delete'],
            permission_classes=[IsAuthenticated], url_path='favorite')
    def favorite(self, request, pk=None):
        return self._relation_action(Favorite, request, pk)

    @action(detail=True, methods=['post', 'delete'],
            permission_classes=[IsAuthenticated], url_path='shopping_cart')
    def shopping_cart(self, request, pk=None):
        return self._relation_action(ShoppingCart, request, pk)

    @action(detail=False, methods=['get'],
            permission_classes=[IsAuthenticated],
            url_path='download_shopping_cart')
    def download_shopping_cart(self, request):
        user = request.user
        recipe_ids = list(user.shopping_carts.values_list('recipe_id',
                                                          flat=True))

        summary = (RecipeIngredient.objects
                   .filter(recipe_id__in=recipe_ids)
                   .values('ingredient__name', 'ingredient__measurement_unit')
                   .annotate(total_quantity=Sum('amount'))
                   .order_by('ingredient__name'))

        today = timezone.localdate()
        recipes = Recipe.objects.filter(
            id__in=recipe_ids).select_related('author')

        lines = [
            'Foodgram – список покупок',
            f'Дата: {today.isoformat()}',
            '',
            'Продукты:',
            *[
                f"{i}. {item['ingredient__name'].capitalize()} "
                f"({item['ingredient__measurement_unit']}) – "
                f"{item['total_quantity']}"
                for i, item in enumerate(summary, start=1)
            ],
            '',
            'Рецепты:',
            *[
                f"• {r.name} — {r.author.username}"
                for r in recipes
            ],
            ''
        ]
        content = '\n'.join(lines)

        return FileResponse(
            content,
            as_attachment=True,
            filename="shopping_list.txt",
            content_type='text/plain'
        )

    @action(detail=True, methods=['get'],
            permission_classes=[AllowAny], url_path='get-link')
    def get_link(self, request, pk=None):
        if not Recipe.objects.filter(pk=pk).exists():
            raise ValidationError({'recipe_id': f'Рецепт c id={pk} не найден'})
        short_url = reverse('recipes:shortlink', kwargs={'recipe_id': pk})
        return Response({'short-link': request.build_absolute_uri(short_url)},
                        status=status.HTTP_200_OK)
