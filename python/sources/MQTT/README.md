# MQTT

[This connector](https://github.com/quixio/quix-samples/tree/main/python/sources/MQTT) demonstrates how to consume data from an MQTT broker and publish that data to a Kafka topic.

## How to run

Create a [Quix](https://portal.cloud.quix.io/signup?utm_campaign=github) account or log-in and visit the `Connectors` tab to use this connector.

Clicking `Set up connector` allows you to enter your connection details and runtime parameters.

Then either: 
* click `Test connection & deploy` to deploy the pre-built and configured container into Quix. 

* or click `Customise connector` to inspect or alter the code before deployment.

## Environment Variables

The connector uses the following environment variables:

- **output**: Name of the output topic to publish to.
- **mqtt_topic**: The MQTT topic to listen to. Can use wildcards e.g. MyTopic/#
- **mqtt_persistent_session**: Have the broker queue messages while this source is
  disconnected. One of `true`, `false` (Default: `false`). See [Connection drops](#connection-drops).

The broker connection comes from the shared **`mqtt-connection`** Variable Group, so this
source, the MQTT Sink and the bundled Mosquitto broker all agree:

- **mqtt_server**: Host address of your MQTT broker, without the protocol prefix (Default: `mqtt`)
- **mqtt_port**: Port of your MQTT broker (Default: `1883`)
- **mqtt_username**: Username to connect to the broker with (Default: `admin`)
- **mqtt_password**: Password to connect to the broker with
- **mqtt_version**: MQTT protocol version. One of `3.1`, `3.1.1`, `5` (Default: `3.1.1`)
- **mqtt_tls_enabled**: Enable TLS. One of `true`, `false` (Default: `false`, since the
  bundled Mosquitto broker listens plaintext on 1883)

`mqtt_version` and `mqtt_tls_enabled` are free text inside the group rather than
dropdowns - the group schema has no options list. Valid values are given above.

## Connection drops

The source reconnects by itself, backing off from 1 to 30 seconds between attempts, and
re-subscribes to `mqtt_topic` every time it gets back in. It keeps retrying for as long
as the broker is merely unreachable, logging a warning every 30 seconds.

It stops with an error, rather than retrying, when the broker rejects it outright: bad
credentials, not authorized, or a denied subscription. At startup it also gives up if the
broker cannot be reached within 20 seconds.

What happens to messages published while the source is disconnected depends on
`mqtt_persistent_session`:

- `false` (default): they are missed. The broker forgets the source when it disconnects.
- `true`: the broker keeps the subscription and delivers the missed messages once the
  source is back. This applies to messages published with QoS 1 or 2, and how many are
  held, and for how long, is up to the broker (with MQTT 5 the source asks for one hour).

Things to know before turning `mqtt_persistent_session` on:

- The session belongs to the deployment's ID, which is the MQTT client ID. A restarted or
  redeployed source picks up where it left off, including messages queued while it was
  stopped.
- The broker also remembers the subscription. After changing `mqtt_topic`, run once with
  `false` to clear the old one, otherwise the source receives both.

Run a single replica either way. Replicas share the client ID, and the broker allows one
connection per client ID, so they would keep disconnecting each other.

## Message format

The Kafka message value is the MQTT payload, unchanged. If the payload is a JSON object,
its `_key` field sets the Kafka message key and its `_timestamp` field (milliseconds since
epoch) sets the Kafka timestamp. Otherwise the key is the MQTT topic and the timestamp is
the time the message was received. Payloads do not have to be JSON.

## Requirements / Prerequisites

You'll need to have an MQTT broker either locally or in the cloud

## Contribute

Submit forked projects to the Quix [GitHub](https://github.com/quixio/quix-samples) repo. Any new project that we accept will be attributed to you and you'll receive $200 in Quix credit.

## Open source

This project is open source under the Apache 2.0 license and available in our [GitHub](https://github.com/quixio/quix-samples) repo.

Please star us and mention us on social to show your appreciation.
