from recipes.management.commands.base_load import BaseLoadCommand
from recipes.models import Tag


class Command(BaseLoadCommand):
    model = Tag
    file_name = 'tags.json'
    fields = ('name', 'slug')
