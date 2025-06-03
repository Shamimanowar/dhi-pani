import paho.mqtt.client as mqtt
import json
import logging
from django.conf import settings
from .models import ApplicationToken, SensorData, Factory
from .serializers import SensorDataSerializer

logger = logging.getLogger(__name__)

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        logger.info("Connected to MQTT Broker!")
        client.subscribe(settings.MQTT_SENSOR_TOPIC)
    else:
        logger.errror(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        logger.info(f"Received message: \n {payload}")
        factory_id = payload.get('factory_id')
        token = payload.pop('token', None)
        if not factory_id or not token:
            logger.warning("Invalid message format: Missing factory_id or token.")
            return
        
        factory = Factory.objects.filter(factory_id=factory_id).first()
        token = ApplicationToken.objects.filter(token=token).first()
        if not factory in token.factories.all():
            logger.warning(f"Token {token} does not have access to factory {factory_id}.")
            return
        
        payload["factory"] = str(factory.id)
        # print(f"Received message on topic {msg.topic}: {payload}")
        
        if not factory:
            logger.warning(f"Factory {factory_id} not found.")
            return
        serializer = SensorDataSerializer(data=payload)
        if not serializer.is_valid():
            logger.warning(f"Invalid data: {serializer.errors}")
            return
        serializer.save()

        logger.info(f"Sensor data saved for factory {factory_id}")
    except Exception as e:
        logger.error(f"Error processing MQTT message: {e}")

def start_mqtt_listener():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, 60)
    client.loop_start()

# Optionally, call start_mqtt_listener() from AppConfig.ready() or a management command
