# Deployment and public URL verification

The package is prepared for deployment. No cloud deployment or public URL has
been created as part of preparing these files.

## Hosting requirements

Choose a service that runs Python 3.12 or this Dockerfile and supports persistent
local storage. SQLite requires one service instance with a local writable disk.
Do not put the database on a shared network filesystem or run replicas against it.
Ephemeral-only/serverless hosting will lose transactions on restart; use a durable
disk or adapt the repository to a managed SQL database first.

Deploy from the project directory, or set your host's root directory to
`finance-tracker-capstone` if you push the surrounding workspace.
Docker platforms should build `Dockerfile`, mount a persistent disk at `/data`,
give the non-root app user write access, and set:

```text
DATABASE_PATH=/data/finance.db
PORT=8000
```

The Docker command honors a provider-supplied PORT. Health path is `/health`.
For a native Python service, build with `pip install -r requirements.txt`, set
DATABASE_PATH inside the host's persistent disk, and start:

```sh
uvicorn finance.api:app --host 0.0.0.0 --port "$PORT" --workers 1 --no-proxy-headers
```

Configure your provider's public HTTPS route to that port. The service needs no
application signing secret because sessions are random, revocable SQL records.
Do not prepopulate a cloud database with the local test database or demo passwords.
Add provider/proxy rate limits for registration/login, request-size limits and
resource monitoring before opening registration to untrusted public traffic.
The capstone does not implement account recovery, MFA or abuse prevention.

## Docker on a server

```sh
docker build -t finance-tracker:1.0.0 .
docker volume create finance-data
docker run -d --name finance-api --restart unless-stopped \
  -p 127.0.0.1:8000:8000 -v finance-data:/data finance-tracker:1.0.0
```

Put an HTTPS reverse proxy in front of localhost:8000. The container runs as
`appuser`, binds to 0.0.0.0 internally and uses one Uvicorn worker. Named volumes
are initialized with the image's /data permissions. Provider-mounted disks may
need their ownership configured separately.

## Check the actual deployment

1. Open your real public `/health` URL from outside the hosting environment.
2. Open `/docs` and ensure registration/login and protected operations work.
3. Run `python scripts/smoke_demo.py YOUR_ACTUAL_HTTPS_ORIGIN`. Replace the argument
   with your real URL; the text here is not a deployable link.
4. In Swagger, create a fictional transaction, restart/redeploy the service, log
   in again and confirm the transaction remains. Delete that fictional record.
5. Enter the API origin in the **Live API URL** row using URL input. Do not upload
   a text file, use localhost, or substitute the Swagger JSON filename.

The smoke script creates a random demo account, removes its test transactions
and category, then revokes its session. The account remains; do not use real data.
Keep a screenshot or command log showing the real URL and successful checks as
your own deployment evidence. The local test report cannot prove public access.

## Persistence and backups

Retain `/data` across redeploys. Back up a live SQLite database through Python's
`sqlite3.Connection.backup()` API or stop the app before copying the entire database
state. Copying only the main file while WAL writes are active can omit transactions.
Test restoring a backup. Do not remove the named volume when stopping the service.

Reference: [FastAPI's Docker deployment guide](https://fastapi.tiangolo.com/deployment/docker/).
