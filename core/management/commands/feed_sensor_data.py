import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from core.models import SensorData, Factory  # Ensure correct imports

class Command(BaseCommand):
    help = "Generate and insert realistic sensor data into the database"

    def add_arguments(self, parser):
        parser.add_argument('factory_uuid', type=str, help='Factory UUID to associate with the sensor data')

    def handle(self, *args, **kwargs):
        num_entries = 1000
        start_time = datetime.strptime("2025-05-23T06:10:34.045215Z", "%Y-%m-%dT%H:%M:%S.%fZ")
        factory_uuid = kwargs['factory_uuid']

        try:
            factory_instance = Factory.objects.get(id=factory_uuid)
        except Factory.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"Factory with ID {factory_uuid} does not exist."))
            return

        data_list = []

        for i in range(num_entries):
            entry = SensorData(
                temperature=round(random.uniform(25.0, 30.0), 1),
                bod=random.randint(5, 30),
                cod=random.randint(50, 200),
                ph=round(random.uniform(6.0, 9.0), 2),
                tds=random.randint(500, 2100),
                do=round(random.uniform(4.5, 8.0), 1),
                color=random.randint(50, 150),
                tss=random.randint(10, 100),
                timestamp=start_time + timedelta(minutes=3 * i),
                factory=factory_instance,
                topic_id=1,
            )
            data_list.append(entry)

        SensorData.objects.bulk_create(data_list)
        self.stdout.write(self.style.SUCCESS(f"Successfully inserted {num_entries} sensor data entries into the database."))