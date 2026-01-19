import json
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings
from recipes.models import Ingredient


class Command(BaseCommand):
    help = "Импорт ингредиентов из JSON-файла в базу данных"

    def handle(self, *args, **kwargs):
        json_path = Path(settings.BASE_DIR) / "data" / "ingredients.json"

        try:
            with open(json_path, "r", encoding="utf-8") as json_file:
                added_count = len(Ingredient.objects.bulk_create(
                    (Ingredient(**entry) for entry in json.load(json_file)),
                    ignore_conflicts=True
                ))
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Добавлено ингредиентов: {added_count}")
                )

        except Exception as error:
            self.stdout.write(
                self.style.ERROR(
                    f"Произошла ошибка при импорте файла {json_path}: {error}"
                )
            )
