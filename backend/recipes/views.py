from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from sqids import Sqids

from recipes.models import Recipe


sqids = Sqids(min_length=3)


class ShortLinkView(APIView):

    def get(self, request, short_id):
        recipe_id = sqids.decode(short_id)[0]
        recipe = get_object_or_404(Recipe, id=recipe_id)
        return Response({'recipe_id': recipe.id})
