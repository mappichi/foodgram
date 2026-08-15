from django.http import Http404, JsonResponse

from recipes.models import Recipe


def get_short_link(request, recipe_id):
    if not Recipe.objects.filter(id=recipe_id).exists():
        raise Http404
    return JsonResponse({'recipe_id': recipe_id})
