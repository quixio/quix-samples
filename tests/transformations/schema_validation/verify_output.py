import json
import os
import time

from produce_test_data import CASES
from quixstreams import Application


def main():
    valid = os.environ["TEST_OUTPUT_TOPIC"]
    rejected = os.environ["TEST_REJECTED_TOPIC"]
    expected = {
        valid: [record for record, error in CASES if error is None],
        rejected: [
            {"record": record, "error": error}
            for record, error in CASES
            if error is not None
        ],
    }
    app = Application(
        broker_address=os.environ["Quix__Broker__Address"],
        consumer_group="verify-validation",
        auto_offset_reset="earliest",
    )
    received = {valid: [], rejected: []}
    with app.get_consumer() as consumer:
        # The app creates its output topics asynchronously during startup.
        deadline = time.monotonic() + 40
        while not expected.keys() <= consumer.list_topics(timeout=5).topics.keys():
            if time.monotonic() >= deadline:
                raise TimeoutError("Output topics were not created")
            time.sleep(0.5)

        consumer.subscribe([valid, rejected])
        while time.monotonic() < deadline:
            msg = consumer.poll(timeout=1)
            if msg is None:
                if received == expected:
                    break
                continue
            if msg.error():
                raise RuntimeError(msg.error())
            assert msg.key() == b"session-1", msg.key()
            received[msg.topic()].append(json.loads(msg.value()))

    assert received == expected, received
    print(
        f"Verified {len(received[valid])} valid and {len(received[rejected])} rejected records"
    )


if __name__ == "__main__":
    main()
