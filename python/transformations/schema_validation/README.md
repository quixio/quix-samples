# JSON Schema validation

Route bad telemetry to a separate Kafka topic and keep processing the rest of the stream.
The sample checks the brake reading used by [Event Detection](../event_detection/).
A missing field, a string such as `"unknown"` or a value outside the range 0–1 goes to the
rejected topic with the original record and the first failed rule.

## How to run

1. In Quix Cloud, open the sample and select **Edit code**.
2. Connect the [Demo Data Source](../../sources/demo_data/) to the input, or choose a topic
   containing JSON objects. Use three different topic names.
3. Deploy the transformation as a service. Connect Event Detection to the valid output.
4. Send the examples below to the input topic and inspect both outputs. The demo source
   normally provides valid readings, so the rejected topic may initially be empty.

## Environment variables

| Name | Suggested topic | Contents |
| --- | --- | --- |
| `input` | `f1-data` | Incoming JSON records |
| `output` | `f1-valid` | Records that match the schema, unchanged |
| `rejected` | `f1-rejected` | Original records with a validation error |

## Example

`{"Brake": 0.8, "Speed": 97}` passes through unchanged. Sending
`{"Brake": 1.2, "Speed": 97}` produces this message on the rejected topic:

```json
{
  "record": {"Brake": 1.2, "Speed": 97},
  "error": {"path": ["Brake"], "rule": "maximum"}
}
```

Both outputs retain the Kafka key. The path points to the value that failed.
For a missing required field, the path points to its parent object, so a missing
`Brake` gives `[]` and the rule `required`.

## Use your own schema

Edit [schema.json](schema.json) using JSON Schema Draft 2020-12 and restart the service.
The app checks the schema at startup and reuses one validator for the stream.
Validation runs after JSON decoding, so malformed JSON bytes are outside this example.
Give the rejected topic the same access restrictions as the input because it contains
the original records.

## Test locally

With Docker Compose running, run this command from the repository root.

```sh
python3 test.py test transformations/schema_validation
```

The test publishes six records to Redpanda and verifies the keys and contents of both
output topics, including a valid reading after four rejected ones.
