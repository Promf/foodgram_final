from django.core.exceptions import SuspiciousOperation
from django.shortcuts import redirect
from recipes.models import Recipe


def shortlink_redirect(request, recipe_id):

    if not Recipe.objects.filter(id=recipe_id).exists():
        raise SuspiciousOperation(f'Рецепт id={recipe_id} не найден')

    return redirect(f'/recipes/{recipe_id}/')
