import json
import os
from pathlib import Path

from dotenv import load_dotenv
from jsonschema import Draft202012Validator, ValidationError
from quixstreams import Application


def main():
    load_dotenv()
    source = os.environ["input"]
    output = os.environ["output"]
    rejected = os.environ["rejected"]
    if len({source, output, rejected}) != 3:
        raise ValueError("input, output and rejected must be distinct topics")

    schema = json.loads(
        Path(__file__).with_name("schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    def validate(record):
        try:
            validator.validate(record)
        except ValidationError as error:
            return {
                "record": record,
                "error": {"path": list(error.path), "rule": error.validator},
            }
        return {"record": record}

    app = Application(
        consumer_group=os.getenv("Quix__Deployment__Id", "schema-validation"),
        auto_offset_reset="earliest",
        auto_create_topics=True,
    )
    records = app.dataframe(app.topic(source))
    checked = records.apply(validate)

    # Keep downstream consumers on the original schema. Only rejected records
    # need the envelope, even if the input itself contains a field named error.
    valid = checked.filter(lambda row: "error" not in row)
    valid.apply(lambda row: row["record"]).to_topic(app.topic(output))
    checked.filter(lambda row: "error" in row).to_topic(app.topic(rejected))
    app.run()


if __name__ == "__main__":
    main()
