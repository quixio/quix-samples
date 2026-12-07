import os
import json
import time
from quixstreams import Application

def main():
    broker_address = os.getenv("Quix__Broker__Address", "kafka:9092")
    topic_name = os.getenv("TEST_OUTPUT_TOPIC", "test-hivemq-output")
    # The broker container publishes ids 0..N-1 and restarts the broker halfway
    # through, so the higher ids only arrive if the source re-subscribed after
    # reconnecting.
    expected_messages = int(os.getenv("TEST_MESSAGE_COUNT", "6"))
    timeout = int(os.getenv("TEST_TIMEOUT", "90"))

    print(f"Consuming from topic: {topic_name}")

    app = Application(broker_address=broker_address, auto_offset_reset="earliest")

    topic = app.topic(topic_name)

    messages = []

    with app.get_consumer() as consumer:
        consumer.subscribe([topic_name])

        deadline = time.time() + timeout
        while len(messages) < expected_messages and time.time() < deadline:
            msg = consumer.poll(timeout=1.0)
            if msg is None or msg.error():
                continue

            value = msg.value()
            key = msg.key()
            if value:
                # The payload is forwarded as-is (bytes), so decode it
                message = json.loads(value.decode('utf-8'))
                messages.append({
                    "key": key.decode('utf-8') if key else None,
                    "value": message
                })

    print(f"Consumed {len(messages)} messages")

    received_ids = {msg["value"].get("id") for msg in messages}
    missing_ids = sorted(set(range(expected_messages)) - received_ids)
    if missing_ids:
        print(f"FAILED: Missing messages with ids {missing_ids}")
        exit(1)

    for i in range(len(messages)):
        msg = messages[i]
        message = msg["value"]
        key = msg["key"]
        print(f"Message {i} (key={key}): {message}")

        if 'id' not in message:
            print(f"FAILED: Message {i} missing 'id' field")
            exit(1)
        if 'message' not in message:
            print(f"FAILED: Message {i} missing 'message' field")
            exit(1)

        # Verify key is derived from MQTT topic
        if key not in ("test/topic", "test-topic"):
            print(f"FAILED: Expected key 'test/topic' or 'test-topic', got '{key}'")
            exit(1)

    print(f"Success: Verified {len(messages)} messages from HiveMQ MQTT source")
    exit(0)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
