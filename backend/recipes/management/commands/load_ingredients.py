import json

from django.conf import settings
from django.core.management.base import BaseCommand

from recipes.models import Ingredient


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        json_path = settings.BASE_DIR / 'data' / 'ingredients.json'
        with json_path.open(encoding='utf-8') as file:
            ingredients = json.load(file)
        ingredients = [
            Ingredient(
                name=item['name'],
                measurement_unit=item['measurement_unit']
            )
            for item in ingredients
        ]
        Ingredient.objects.bulk_create(ingredients, ignore_conflicts=True)
        print('Список ингредиентов успешно загружен.')
