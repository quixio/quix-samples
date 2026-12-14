import json
import os
import time
from quixstreams import Application
from quixstreams.sinks.core.list import ListSink


def main():
    broker_address = os.getenv("Quix__Broker__Address", "kafka:9092")
    output_topic = os.getenv("TEST_OUTPUT_TOPIC", "test-mqtt-output")
    timeout = int(os.getenv("TEST_TIMEOUT", "40"))
    min_expected_count = int(os.getenv("TEST_MIN_EXPECTED_COUNT", "1"))

    print(f"Consuming from output topic: {output_topic}")

    app = Application(
        broker_address=broker_address,
        consumer_group=f"test-consumer-{int(time.time())}",
        auto_offset_reset="earliest"
    )

    topic = app.topic(output_topic, value_deserializer="bytes")
    list_sink = ListSink()

    sdf = app.dataframe(topic)
    sdf.sink(list_sink)

    app.run(timeout=timeout, count=min_expected_count)

    message_count = len(list_sink)
    print(f"Received {message_count} messages from output topic")

    if message_count < min_expected_count:
        print(f"FAILED: Expected at least {min_expected_count} messages, got {message_count}")
        exit(1)

    # The publisher sends ids 0..N-1 and restarts the broker halfway through, so the
    # higher ids only arrive if the source re-subscribed after reconnecting.
    received_ids = set()
    for i in range(message_count):
        message = list_sink[i]
        print(f"Message {i}: {message}")

        # ListSink returns dicts; the payload is in the 'value' key as bytes
        payload = message.get("value", message) if isinstance(message, dict) else message
        try:
            data = json.loads(payload)
        except (TypeError, ValueError):
            print(f"FAILED: Message {i} is not the JSON payload that was published")
            exit(1)

        if "id" not in data:
            print(f"FAILED: Message {i} should contain 'id' field")
            exit(1)

        if "value" not in data:
            print(f"FAILED: Message {i} should contain 'value' field")
            exit(1)

        received_ids.add(data["id"])

    missing_ids = sorted(set(range(min_expected_count)) - received_ids)
    if missing_ids:
        print(f"FAILED: Missing messages with ids {missing_ids}")
        exit(1)

    print(f"Success: Verified {message_count} messages with correct structure")
    exit(0)


if __name__ == "__main__":
    main()
