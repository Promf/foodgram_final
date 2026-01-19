from django.contrib import admin
from django.utils.html import mark_safe
from django.contrib.auth.admin import UserAdmin
from recipes.models import (User, Subscription, Recipe, Ingredient,
                            RecipeIngredient, Favorite, ShoppingCart)


class RelatedYesNoFilterBase(admin.SimpleListFilter):
    LOOKUPS = (
        ('yes', 'Да'),
        ('no', 'Нет')
    )
    related_field = ''

    def lookups(self, request, model_admin):
        return self.LOOKUPS

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return (queryset.filter(
                **{f'{self.related_field}__isnull': False}).distinct())
        if self.value() == 'no':
            return (queryset.filter(
                **{f'{self.related_field}__isnull': True}).distinct())
        return queryset


class HasRecipesFilter(RelatedYesNoFilterBase):
    title = 'Есть рецепты'
    parameter_name = 'has_recipes'
    related_field = 'recipes'


class HasSubscriptionsFilter(RelatedYesNoFilterBase):
    title = 'Есть подписки'
    parameter_name = 'has_subscriptions'
    related_field = 'subscriptions'


class HasFollowersFilter(RelatedYesNoFilterBase):
    title = 'Есть подписчики'
    parameter_name = 'has_followers'
    related_field = 'author_subscriptions'


class IsInRecipesFilter(RelatedYesNoFilterBase):
    title = 'Есть в рецептах'
    parameter_name = 'is_in_recipes'
    related_field = 'recipes'


class CookingTimeFilter(admin.SimpleListFilter):
    title = 'Время готовки'
    parameter_name = 'cooking_time'

    def lookups(self, request, model_admin):
        recipes = Recipe.objects.all()
        cooking_times = [r.cooking_time for r in recipes if r.cooking_time]
        if len(set(cooking_times)) < 3:
            return ()
        min_time = min(cooking_times)
        max_time = max(cooking_times)
        threshold1 = min_time + (max_time - min_time) // 3
        threshold2 = min_time + 2 * (max_time - min_time) // 3
        count_fast = recipes.filter(cooking_time__lte=threshold1).count()
        count_medium = recipes.filter(
            cooking_time__gt=threshold1, cooking_time__lte=threshold2).count()
        count_slow = recipes.filter(cooking_time__gt=threshold2).count()
        self.threshold1 = threshold1
        self.threshold2 = threshold2
        return [
            ('fast', f'Быстрые (< {threshold1} мин ({count_fast}))'),
            ('medium', f'Средние {threshold2} мин ({count_medium})'),
            ('long', f'Долгие (> {threshold2} мин, {count_slow})'),
        ]

    def queryset(self, request, recipes):
        if not self.value():
            return recipes
        if self.value() == 'fast':
            return recipes.filter(cooking_time__lte=self.threshold1)
        elif self.value() == 'medium':
            return recipes.filter(cooking_time__gt=self.threshold1,
                                  cooking_time__lte=self.threshold2)
        return recipes.filter(cooking_time__gt=self.threshold2)


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


class CountMixin:
    @admin.display(description='Рецепты')
    def recipes_count(self, instance):
        return instance.recipes.count()


@admin.register(User)
class UserAdminPanel(CountMixin, UserAdmin):
    list_display = ('id', 'username', 'full_name', 'email', 'avatar_display',
                    'recipes_count', 'subscriptions_count', 'followers_count')
    search_fields = ('email', 'username')
    list_filter = ('is_staff', 'is_superuser', HasRecipesFilter,
                   HasSubscriptionsFilter, HasFollowersFilter)

    @admin.display(description='ФИО')
    def full_name(self, user):
        return f"{user.first_name} {user.last_name}".strip()

    @admin.display(description='Аватар')
    @mark_safe
    def avatar_display(self, user):
        if user.avatar and hasattr(user.avatar, 'url'):
            return mark_safe(
                f'<img src="{user.avatar.url}" width="25" height="25"/>')
        return ''

    @mark_safe
    @admin.display(description='Подписчики')
    def followers_count(self, user):
        return user.author_subscriptions.count()

    @mark_safe
    @admin.display(description='Подписки')
    def subscriptions_count(self, user):
        return user.subscriptions.count()


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'follower', 'following')
    search_fields = ('follower__username', 'following__username')


@admin.register(Ingredient)
class IngredientAdmin(CountMixin, admin.ModelAdmin):
    list_display = ('id', 'name', 'measurement_unit', 'recipes_count')
    search_fields = ('name', 'measurement_unit')
    list_filter = ('measurement_unit', IsInRecipesFilter)


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'cooking_time', 'author',
                    'favorites_count', 'ingredients_display', 'image_display')
    search_fields = ('name', 'author__username')
    list_filter = ('pub_date', 'author', CookingTimeFilter)
    inlines = [RecipeIngredientInline]

    @admin.display(description='Ингредиенты')
    def ingredients_display(self, recipe):
        return mark_safe(
            '<br>'.join(
                f"{i.ingredient.name} ({i.amount} "
                f"{i.ingredient.measurement_unit})"
                for i in recipe.recipe_ingredients.all()
            )
        )

    @admin.display(description='Картинка')
    def image_display(self, recipe):
        if recipe.image and hasattr(recipe.image, 'url'):
            return mark_safe(
                f'<img src="{recipe.image.url}" width="50" height="50"/>')
        return ''

    @admin.display(description='В избранном')
    def favorites_count(self, recipe):
        return recipe.favorited.count()


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipe', 'ingredient', 'amount')
    search_fields = ('recipe__name', 'ingredient__name')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')


@admin.register(ShoppingCart)
class ShoppingCartAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'recipe')
    search_fields = ('user__username', 'recipe__name')
