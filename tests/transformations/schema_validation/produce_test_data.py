import json
import os

from quixstreams import Application

# The final reading must still reach the output after invalid records.
# Each case supplies the original value and its expected validation error.
CASES = [
    ({"Brake": 0, "Speed": 80, "error": False}, None),
    ({"Speed": 90}, {"path": [], "rule": "required"}),
    ({"Brake": "0.8"}, {"path": ["Brake"], "rule": "type"}),
    ({"Brake": -0.1}, {"path": ["Brake"], "rule": "minimum"}),
    ({"Brake": 1.2}, {"path": ["Brake"], "rule": "maximum"}),
    ({"Brake": 1, "Speed": 45}, None),
]


def main():
    app = Application(broker_address=os.environ["Quix__Broker__Address"])
    with app.get_producer() as producer:
        for record, _ in CASES:
            producer.produce(
                topic=os.environ["TEST_INPUT_TOPIC"],
                key=b"session-1",
                value=json.dumps(record).encode(),
            )
        producer.flush()


if __name__ == "__main__":
    main()
