import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from core.models import SensorData, Factory  # Ensure correct imports

class Command(BaseCommand):
    help = "Generate and insert sensor data into the database"

    def handle(self, *args, **kwargs):
        num_entries = 500
        start_time = datetime.strptime("2025-05-24T06:10:34.045215Z", "%Y-%m-%dT%H:%M:%S.%fZ")
        factory_uuid = "41f60eef-9ba0-4f2d-b43a-5111bff083ba"

        try:
            factory_instance = Factory.objects.get(id=factory_uuid)
        except Factory.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"Factory with ID {factory_uuid} does not exist."))
            return

        data_list = []

        for i in range(num_entries):
            sensor_entry = SensorData(
                topic_id=random.randint(1, 10),
                ph=round(random.uniform(6.0, 9.0), 2),
                do=round(random.uniform(300.0, 450.0), 1),
                tds=random.randint(800, 900),
                tss=random.randint(50, 100),
                bod=random.randint(20, 40),
                cod=random.randint(100, 150),
                color=random.randint(120, 160),
                temperature=round(random.uniform(35.0, 45.0), 1),
                timestamp=start_time + timedelta(minutes=3 * i),
                factory=factory_instance  # Correctly linking to ForeignKey instance
            )
            data_list.append(sensor_entry)

        SensorData.objects.bulk_create(data_list)
        self.stdout.write(self.style.SUCCESS(f"Successfully inserted {num_entries} sensor data entries into the database."))