from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    
    def ready(self):
        import core.signals  # Ensure signals are imported when the app is ready
        from core.mqtt_service import start_mqtt_listener
        start_mqtt_listener()
