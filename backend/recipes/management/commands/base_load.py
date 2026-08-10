import json

from django.conf import settings
from django.core.management.base import BaseCommand


class BaseLoadCommand(BaseCommand):
    model = None
    file_name = None
    fields = ()

    def handle(self, *args, **kwargs):
        try:
            json_path = settings.BASE_DIR / 'data' / self.file_name
            with json_path.open(encoding='utf-8') as file:
                data = json.load(file)
            objects = [
                self.model(
                    **{
                        field: item[field]
                        for field in self.fields
                    }
                )
                for item in data
            ]
            created = self.model.objects.bulk_create(
                objects,
                ignore_conflicts=True
            )
            print(
                f'Фикстура {self.file_name} загружена.\n'
                f'Добавлено {len(created)} записей.')
        except Exception as error:
            print(f'Ошибка при загрузке {self.file_name}: {error}')
