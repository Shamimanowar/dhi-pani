import paho.mqtt.client as mqtt
import json
from django.conf import settings
from .models import SensorData, Factory

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
        client.subscribe(settings.MQTT_SENSOR_TOPIC)
    else:
        print(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        factory_id = payload.get('factory_id')
        topic_id = payload.get('topic_id')
        factory = Factory.objects.filter(factory_id=factory_id).first()
        if not factory:
            print(f"Factory {factory_id} not found.")
            return
        SensorData.objects.create(
            factory=factory,
            topic_id=topic_id,
            ph=payload.get('ph'),
            do=payload.get('do'),
            tds=payload.get('tds'),
            tss=payload.get('tss'),
            bod=payload.get('bod'),
            cod=payload.get('cod'),
            color=payload.get('color'),
            temperature=payload.get('temperature'),
        )
        print(f"Sensor data saved for factory {factory_id}")
    except Exception as e:
        print(f"Error processing MQTT message: {e}")

def start_mqtt_listener():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.MQTT_BROKER_HOST, settings.MQTT_BROKER_PORT, 60)
    client.loop_start()

# Optionally, call start_mqtt_listener() from AppConfig.ready() or a management command
