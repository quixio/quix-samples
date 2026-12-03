# Test Manager

The **Test Manager** is a managed service. It registers test sessions and lets you search and review them. It reads the session data from the Quix Lake.

## How to Run

1. Create or log in to your Quix account.
2. Go to **Deployments → New deployment** and pick **Test Manager**.
3. Fill in the required parameters (see below), then deploy.

> **Managed Service:**
> Quix hosts and runs the container image. You only give the configuration.

## Configuration

- **mongoUrlSecret** (required): The secret that holds the MongoDB connection string of the Test Manager registry.
- **apiTokenSecret** (required): The secret that holds the static bearer token for service clients of the Test Manager API.
- **lakeTable** (optional): The lake table the Test Manager reads.
- **lakeSessionPartitions** (optional): The partition levels that address a session, outermost first.

The deployment has a public URL. The workspace blob storage binds to the service.
