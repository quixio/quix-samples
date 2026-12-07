from quixstreams import Application
import os

# A local MQTT source rather than the one bundled with quixstreams: it re-subscribes
# after a connection drop and fails loudly when the broker rejects it.
from mqtt_source import MQTTSource

# for local dev, load env vars from a .env file
from dotenv import load_dotenv
load_dotenv()


def on_connect_success():
    print("CONNECTED!")


def on_connect_failure(err):
    print(f"ERROR! Failed to connect to MQTT broker: {err}")
    raise err


def main():
    mqtt_topic = os.getenv("mqtt_topic")
    mqtt_port = os.getenv("mqtt_port", "")
    output_topic_name = os.getenv("output")

    if not output_topic_name:
        raise ValueError("output (topic) environment variable is required")
    if not mqtt_topic:
        raise ValueError("mqtt_topic must be supplied")
    if not mqtt_port.isnumeric():
        raise ValueError("mqtt_port must be a numeric value")

    mqtt_username = os.getenv("mqtt_username")
    mqtt_password = os.getenv("mqtt_password")

    # mqtt_tls_enabled comes from the shared mqtt-connection Variable Group, so this
    # source and the MQTT Sink agree on TLS. The bundled Mosquitto broker listens
    # plaintext on 1883, hence the default.
    mqtt_tls_enabled = os.getenv("mqtt_tls_enabled", "false").lower() == "true"

    # Off by default: the broker forgets this client while it is disconnected, so
    # messages published during a connection drop are missed. Turn on to have the
    # broker queue them (QoS 1) until the source is back.
    mqtt_persistent_session = (
        os.getenv("mqtt_persistent_session", "false").lower() == "true"
    )

    app = Application()
    output_topic = app.topic(output_topic_name, value_serializer="bytes")
    source = MQTTSource(
        topic=mqtt_topic,
        client_id=os.getenv("Quix__Deployment__Id", "default"),
        server=os.environ["mqtt_server"],
        port=int(mqtt_port),
        username=mqtt_username,
        password=mqtt_password,
        version=os.getenv("mqtt_version", "3.1.1"),
        tls_enabled=mqtt_tls_enabled,
        persistent_session=mqtt_persistent_session,
        on_client_connect_success=on_connect_success,
        on_client_connect_failure=on_connect_failure,
    )
    app.add_source(source, output_topic)
    app.run()


if __name__ == "__main__":
    main()
