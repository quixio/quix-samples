# Prometheus

This sample demonstrates how to deploy and use Prometheus for monitoring in your environment. This configuration uses the official Prometheus Docker image and a custom configuration file. Please note: this image is provided by Prometheus and is offered as-is, with no specific support from Quix.

## How to Run

1. Log in or sign up at [Quix](https://portal.cloud.quix.io/signup?utm_campaign=github) and navigate to the Code Samples section.
2. Click **Deploy** to launch a pre-built container.
3. State is enabled by default (2 GB at `/app/state`). Run exactly one replica: replicas share the state volume, and two prometheus processes on one data directory corrupt it. With State off the service still starts, keeps its data on the container disk and loses it on every restart. With State on it runs only on the state volume: if the volume is not writable after 3 checks, 5 seconds apart, it exits with an error.
4. Adjust dockerfile for your retention needs or apply additional config in prometheus.yml.

For more configuration options and details, refer to:

- [Prometheus Configuration Documentation](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)
- [Prometheus Docker Hub](https://hub.docker.com/r/prom/prometheus)

## Contribute

Feel free to fork this project on the [GitHub](https://github.com/quixio/quix-samples) repository and contribute your enhancements. Any accepted contributions will be attributed accordingly.

## License & Support

This project is open source under the Apache 2.0 license and available in our [GitHub](https://github.com/quixio/quix-samples) repo. Remember, this image is provided by Prometheus and is offered as-is, with no Prometheus specific support from Quix.
