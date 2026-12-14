# InfluxDB v3 (alpha)

This sample demonstrates how to deploy and use InfluxDB v3 as a time series database in your Quix Cloud pipeline. 

Please note: this image is provided by Influx and is offered as-is, with no specific support from Quix. For any support, contact Influx directly.

[!WARNING]
This offering is currently in alpha and intended only for simple testing/validation.
Only local file storage is supported in this implementation.

You can learn more about InfluxDB3 [from their documentation](https://docs.influxdata.com/influxdb3/core/).

## Configuration

This sample uses the shared **`influxdb3-config`** variable group, so the server and
every client (source/sink) read the same connection details and token. Assign the group
to this deployment (or your project/environment) with:

- **INFLUXDB3_HOST** — base URL clients use to reach the server, including the `http://` scheme and port so the gRPC/Flight client stays on plaintext (default `http://influxdb3:80`)
- **INFLUXDB3_USE_TOKEN** — set to `true` to enable authentication; leave `false` to run without auth (default `false`).
- **INFLUXDB3_TOKEN** — admin token, secret (default `CHANGE_ME`). Only used when `INFLUXDB3_USE_TOKEN` is `true`, in which case it must start with `apiv3_`; it seeds server auth on first boot and authenticates clients.
- **INFLUXDB3_DATABASE** — default database clients read/write (default `quix`)
- **INFLUXDB3_ORG** — organization id; required by some clients (e.g. Quix Streams) but not used by InfluxDB 3 Core (default `quix`)

The container also reads two optional standalone overrides: `INFLUXDB3_NODE_ID` (default `node0`)
and `INFLUXDB3_OBJECT_STORE` (default `file`).

## How to Run

1. Create an account or log in to your [Quix](https://portal.cloud.quix.io/signup?utm_campaign=github) account and navigate to the Code Samples section.
2. Assign the `influxdb3-config` variable group. To enable authentication, set `INFLUXDB3_USE_TOKEN` to `true` and provide an `INFLUXDB3_TOKEN` starting with `apiv3_`; otherwise leave `INFLUXDB3_USE_TOKEN` as `false` to run without auth.
3. Click `Deploy` to launch a pre-built container in Quix.
4. State is enabled by default (5 GB at `/app/state`). Run exactly one replica: replicas share the state volume, and two influxdb3 processes on one data directory corrupt it. With State off the service still starts, keeps its data on the container disk and loses it on every restart. With State on it runs only on the state volume: if the volume is not writable after 3 checks, 5 seconds apart, it exits with an error. Credentials are applied when the data directory is first initialised; changing them later does not update an existing database.

## How to Use
To interact with InfluxDB v3 from your pipeline, either use one of the no-code [influxdb3 connectors](https://quix.io/integrations?category=Time+series+DB)
in Quix Cloud or use a Quix Streams [InfluxDBSource](https://quix.io/docs/quix-streams/connectors/sources/influxdb3-source.html) or [InfluxDB3Sink](https://quix.io/docs/quix-streams/connectors/sinks/influxdb3-sink.html) directly.

Assign the same `influxdb3-config` variable group to those clients so they connect with the
matching host, token, database and org — no need to copy the values by hand.

## Contribute

Feel free to fork this project on the [GitHub](https://github.com/quixio/quix-samples) repository and contribute your enhancements. Any accepted contributions will be attributed accordingly.

## License & Support

This project is open source under the Apache 2.0 license and available in our [GitHub](https://github.com/quixio/quix-samples) repo. Remember, this image is provided by Influx and is offered as-is, with no InfluxDB specific support from Quix.