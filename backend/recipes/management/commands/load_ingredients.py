from recipes.management.commands.base_load import BaseLoadCommand
from recipes.models import Ingredient


class Command(BaseLoadCommand):
    model = Ingredient
    file_name = 'ingredients.json'
    fields = ('name', 'measurement_unit')
