import json
from pathlib import Path

from django.core.management.base import BaseCommand

from recipes.models import Ingredient


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        foodgram_dir = Path(__file__).resolve().parents[4]
        json_path = foodgram_dir / 'data' / 'ingredients.json'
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
