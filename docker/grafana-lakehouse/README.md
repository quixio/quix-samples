# Grafana for Quix Lakehouse

This sample deploys Grafana with the [Quix Lakehouse data source](https://github.com/quixio/quixlakehouse-datasource) installed and configured, so you can query your lakehouse tables in dashboards, Explore and alert rules without writing SQL.

It runs the image `ghcr.io/quixio/quixlakehouse-grafana`, which is built and published from the data source's own repository.

## Configuration

- **GF_SECURITY_ADMIN_PASSWORD** — password for the Grafana admin user, secret. Applied when Grafana first creates the user.
- **GF_SECURITY_SECRET_KEY** — key Grafana encrypts the stored lakehouse token with, secret. Set it before the first start.
- **GF_SERVER_ROOT_URL** — public URL of the deployment, optional. Grafana builds login redirects and share links from it.

The lakehouse address and token are not variables of this sample. The deployment binds blob storage, and Quix then provides `Quix__Lakehouse__Query__Url` and `Quix__Lakehouse__Query__AuthToken` to the container. The data source `QuixLakeHouse` is created from them on the first start. If your platform does not provide them, the service stops at startup and says so; add the two as deployment variables in that case.

## How to Run

1. Log in or sign up at [Quix](https://portal.cloud.quix.io/signup?utm_campaign=github) and navigate to the Code Samples section.
2. Click **Deploy** to launch a pre-built container.
3. Set `GF_SECURITY_ADMIN_PASSWORD` and `GF_SECURITY_SECRET_KEY`.
4. State is enabled by default (1 GB). Grafana's database is copied to the state volume every 10 seconds and restored on the next start, so dashboards, users and data source edits survive restarts. Without state they are lost on restart.
5. Open the public URL of the deployment and sign in as `admin`.

## Contribute

Feel free to fork this project on the [GitHub](https://github.com/quixio/quix-samples) repository and contribute your enhancements. Any accepted contributions will be attributed accordingly.

## License & Support

This project is open source under the Apache 2.0 license and available in our [GitHub](https://github.com/quixio/quix-samples) repo. The data source plugin is open source under the Apache 2.0 license in its own [repository](https://github.com/quixio/quixlakehouse-datasource); Grafana itself is provided by Grafana Labs and is offered as-is.
