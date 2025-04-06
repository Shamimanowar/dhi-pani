import json
import logging
import os
from enum import Enum

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db.models import Model
from core.models import Profession

logger = logging.getLogger(__name__)


class DataFilePath(Enum):
    PROFESSION = 'professions.json'


class Command(BaseCommand):
    def get_seed_data(self, path: DataFilePath) -> list:
        payload = []
        seed_file_path = os.path.join(settings.BASE_DIR, 'data', path.value)
        with open(seed_file_path, 'rb') as seed_file:
            payload = json.load(seed_file)
            logger.debug(f"Loaded {len(payload)} professions from seed file...")
        return payload

    def seed_for(self, model: Model, file_path: DataFilePath):
        logger.info(f'Seeding from --> {file_path.value}')
        data = self.get_seed_data(file_path)
        model_name = str(model.__name__)

        for entry in data:
            payload = {
                'name': entry['name'],
                'description': entry['description'],
            }

            if 'id' in entry:
               payload['rel_id'] = int(entry['id'])

            try:
                obj, created = model.objects.get_or_create(**payload)
                state_txt = 'Created' if created else 'Found'
                logger.info(f"{state_txt} --> {model_name} entry with name {payload['name']} at ID --> {obj.id}")

                if created:
                    logger.info(f"Created object: {obj.name} | {obj.id}")

            except Exception as ex:
                logger.exception(ex.__str__())

        logger.info(f"Done seeding {model_name} model")

    def handle(self, *args, **options):
        self.seed_for(Profession, file_path=DataFilePath.PROFESSION)
