import django_filters
from .models import SensorData

class SensorDataFilter(django_filters.FilterSet):
    timestamp_from = django_filters.DateTimeFilter(field_name="timestamp", lookup_expr="gte")
    timestamp_to = django_filters.DateTimeFilter(field_name="timestamp", lookup_expr="lte")

    class Meta:
        model = SensorData
        fields = ["timestamp_from", "timestamp_to"]
