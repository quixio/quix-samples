# MongoDB

This sample demonstrates how to deploy and use MongoDB in your pipeline. Please note: this image is provided by MongoDB and is offered as-is, with no specific support from Quix.

## Using with a Quix Cloud MongoDB Connector

This deployment will work seamlessly with the [Quix Cloud MongoDB sink connector](https://github.com/quixio/quix-samples/tree/main/python/destinations/mongodb).

Assign the same `mongodb-connection` variable group to the connector and it picks up
this service's connection automatically - no need to copy the values by hand:

```shell
MONGO_HOST="mongodb"      # the internal service name
MONGO_PORT="27017"
MONGO_USER="admin"
MONGO_PASSWORD="<YOUR PASSWORD>"
```

## Configuration

This sample uses the shared **`mongodb-connection`** variable group, so the server and
every client (such as the MongoDB Sink) read the same connection details. Assign the group
to this deployment (or your project/environment) with:

- **MONGO_HOST** — host address clients use to reach the server (default `mongodb`, the internal service name)
- **MONGO_PORT** — port clients connect on (default `27017`)
- **MONGO_USER** — root username the server is initialised with (default `admin`)
- **MONGO_PASSWORD** — root password for that user, secret

The mongo image itself reads `MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD`;
`init.sh` maps the group values onto those names.

## How to Run

1. Log in or sign up at [Quix](https://portal.cloud.quix.io/signup?utm_campaign=github) and navigate to the Code Samples section.
2. Click **Deploy** to launch a pre-built container.
3. Assign the `mongodb-connection` variable group, setting at least `MONGO_PASSWORD`.
4. State is enabled by default (5 GB at `/app/state`). Run exactly one replica: replicas share the state volume, and two mongod processes on one data directory corrupt it. With State off the service still starts, keeps its data on the container disk and loses it on every restart. With State on it runs only on the state volume: if the volume is not writable after 3 checks, 5 seconds apart, it exits with an error. To start with an empty database, clear the state of the deployment. Credentials are applied when the data directory is first initialised; changing them later does not update an existing database.

For more configuration options and details, refer to [Mongo Docker Hub](https://hub.docker.com/_/mongo).


## Contribute

Feel free to fork this project on the [GitHub](https://github.com/quixio/quix-samples) repository and contribute your enhancements. Any accepted contributions will be attributed accordingly.

## License & Support

This project is open source under the Apache 2.0 license and available in our [GitHub](https://github.com/quixio/quix-samples) repo. Remember, this image is provided by the [docker community](https://github.com/docker-library/mongo) and is offered as-is, with no MongoDB specific support from Quix.
