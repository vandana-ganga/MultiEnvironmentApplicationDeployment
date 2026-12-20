# Multi-Environment Ticket Management – Docker Deployment

A ticket management application with a **development** and a **production** Flask backend and a **React** frontend that talks to both. Everything runs in containers, started with Docker Compose.

Source application: <https://github.com/mohanDevOps-arch/MultienvApp>

---

## Contents

1. [Architecture](#1-architecture)
2. [Prerequisites](#2-prerequisites)
3. [Quick start](#3-quick-start)
4. [Access URLs and ports](#4-access-urls-and-ports)
5. [Infrastructure setup](#5-infrastructure-setup)
6. [Docker configuration explained](#6-docker-configuration-explained)
7. [Environment variables](#7-environment-variables)
8. [Step-by-step deployment guide](#8-step-by-step-deployment-guide)
9. [Testing and verification](#9-testing-and-verification)
10. [Screenshots and evidence](#10-screenshots-and-evidence)
11. [Troubleshooting](#11-troubleshooting)
12. [Changes made to the source application](#12-changes-made-to-the-source-application)
13. [Assumptions and limitations](#13-assumptions-and-limitations)

---

## 1. Architecture

```
                         Browser
                            │
          ┌─────────────────┼──────────────────────────────┐
          │ :3000           │ :3001 (direct)               │ :3002 (direct)
          ▼                 │                              │
 ┌──────────────────┐       │                              │
 │ frontend (nginx) │       │                              │
 │  React build     │       │                              │
 │  /, /dev, /prod  │       │                              │
 │                  │ /api/dev/*  ┌──────────────────┐     │
 │  reverse proxy ──┼────────────►│ backend-dev      │◄────┘
 │                  │             │ Flask dev server │
 │                  │ /api/prod/* ├──────────────────┤
 │                  ├────────────►│ backend-prod     │◄──── :3002
 └──────────────────┘             │ Gunicorn         │
                                  └────────┬─────────┘
                                           │ mongodb://mongodb:27017
                                           ▼
                                  ┌──────────────────┐
                                  │ mongodb (7.0)    │  databases:
                                  │ internal only    │  tickets_dev, tickets_prod
                                  └──────────────────┘
             all containers on the user-defined bridge network "multienv-net"
```

| Service        | Image / base                         | Container port | Host port     | Role |
|----------------|--------------------------------------|----------------|---------------|------|
| `frontend`     | `node:20-alpine` → `nginx:1.27-alpine` | 3000         | 3000          | Serves the React SPA and proxies API calls to both backends |
| `backend-dev`  | `python:3.12-slim`                   | 3001           | 3001          | Flask dev server (debug + auto-reload), database `tickets_dev` |
| `backend-prod` | `python:3.12-slim`                   | 3002           | 3002          | Gunicorn (2 workers, non-root user), database `tickets_prod` |
| `mongodb`      | `mongo:7.0`                          | 27017          | not published | Data store, reachable only inside the Docker network |

**Why the frontend proxies the API:** the original frontend called `http://localhost:3001` and `http://localhost:3002` straight from the browser. That only works when the browser runs on the same machine as Docker. Opening the app from another machine (for example `http://<EC2-IP>:3000`) makes the browser look for its *own* `localhost`. The frontend now calls relative URLs (`/api/dev/tickets`, `/api/prod/tickets`), and nginx forwards them to `backend-dev:3001` and `backend-prod:3002` over the Docker network. This works from any host or IP and avoids CORS.

---

## 2. Prerequisites

| Tool           | Version used / tested            | Notes |
|----------------|----------------------------------|-------|
| Docker Engine  | 27.5.1                           | Docker Desktop on Windows/macOS, or Docker Engine on Linux |
| Docker Compose | v2.32.4 (`docker compose` plugin) | Comes with Docker Desktop; on Linux install `docker-compose-plugin` |
| Git            | any recent version               | To clone the repository |
| Free ports     | 3000, 3001, 3002                 | Must not be in use on the host |
| Resources      | ~2 GB RAM, ~3 GB disk            | The frontend build (`npm install`) is the heaviest step |

You do **not** need Node.js or Python on the host. Both are used only inside the images.

---

## 3. Quick start

```bash
git clone <this-repository-url>
cd <repository-folder>
docker compose up -d --build      # first build takes ~4-5 min (npm install)
docker compose ps                 # all 4 containers should show (healthy)
```

Then open <http://localhost:3000>.

Stop everything:

```bash
docker compose down        # keeps the MongoDB data volume
docker compose down -v     # also deletes the data volume
```

---

## 4. Access URLs and ports

Replace `[IP]` with `localhost` for a local deployment, or with the EC2 public IP.

| What                                    | URL                                   |
|-----------------------------------------|---------------------------------------|
| **Frontend dashboard**                  | `http://[IP]:3000`                    |
| **Development environment (frontend)**  | `http://[IP]:3000/dev`                |
| **Production environment (frontend)**   | `http://[IP]:3000/prod`               |
| Dev tickets API (via frontend proxy)    | `http://[IP]:3000/api/dev/tickets`    |
| Prod tickets API (via frontend proxy)   | `http://[IP]:3000/api/prod/tickets`   |
| Dev backend: add/complete/delete UI     | `http://[IP]:3001/`                   |
| Dev backend: API                        | `http://[IP]:3001/api/tickets`        |
| Dev backend: health                     | `http://[IP]:3001/health`             |
| Prod backend: add/complete/delete UI    | `http://[IP]:3002/`                   |
| Prod backend: API                       | `http://[IP]:3002/api/tickets`        |
| Prod backend: health                    | `http://[IP]:3002/health`             |
| Frontend health                         | `http://[IP]:3000/nginx-health`       |

> The React pages only **display** tickets (completed and pending). To **create, complete or delete** tickets, use each backend's own page on port 3001 or 3002. This is how the source application was designed.

---

## 5. Infrastructure setup

### 5.1 Option A – local environment (used for this deployment)

| Item             | Value |
|------------------|-------|
| OS               | Windows 11 Home (10.0.26300) |
| Container runtime| Docker Desktop – Docker Engine 27.5.1, Compose v2.32.4 |
| Network          | User-defined bridge network `multienv-net` (created by Compose) |
| Published ports  | 3000, 3001, 3002 on `0.0.0.0` (MongoDB 27017 is **not** published) |
| Persistent data  | Named volume `multienv-mongo-data` mounted at `/data/db` |

**Local network setup:**
- Compose creates the `multienv-net` bridge network. Each container gets a private IP, and Docker's built-in DNS (`127.0.0.11`) resolves service names (`mongodb`, `backend-dev`, `backend-prod`).
- Only the three application ports are published to the host. MongoDB stays reachable only from inside the network.
- To reach the app from another device on the same LAN, use `http://<your-PC-LAN-IP>:3000` and allow ports 3000-3002 through Windows Defender Firewall.

### 5.2 Option B – AWS EC2

1. **Launch the instance**
   - AMI: Ubuntu Server 24.04 LTS (or Amazon Linux 2023)
   - Instance type: **t2.medium / t3.medium** (2 vCPU, 4 GB RAM). A t2.micro's 1 GB RAM is not enough for the React build.
   - Storage: 20 GB gp3
   - Key pair: create or choose one and download the `.pem` file
   - Auto-assign public IP: enabled

2. **Security group** (inbound rules)

   | Type       | Protocol | Port | Source           | Purpose |
   |------------|----------|------|------------------|---------|
   | SSH        | TCP      | 22   | *My IP*          | Admin access |
   | Custom TCP | TCP      | 3000 | 0.0.0.0/0        | Frontend |
   | Custom TCP | TCP      | 3001 | 0.0.0.0/0 (or My IP) | Dev backend |
   | Custom TCP | TCP      | 3002 | 0.0.0.0/0 (or My IP) | Prod backend |

   Outbound: allow all (default). **Do not** open 27017.

3. **Connect and install Docker** (Ubuntu)

   ```bash
   ssh -i my-key.pem ubuntu@<EC2-PUBLIC-IP>

   sudo apt-get update
   sudo apt-get install -y ca-certificates curl git
   curl -fsSL https://get.docker.com | sudo sh        # Docker Engine + compose plugin
   sudo usermod -aG docker $USER && newgrp docker     # run docker without sudo
   docker --version && docker compose version
   ```

   Amazon Linux 2023 alternative:

   ```bash
   sudo dnf install -y docker git
   sudo systemctl enable --now docker
   sudo usermod -aG docker ec2-user && newgrp docker
   sudo mkdir -p /usr/local/lib/docker/cli-plugins
   sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
        -o /usr/local/lib/docker/cli-plugins/docker-compose
   sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
   ```

4. **Deploy:** clone the repository and run `docker compose up -d --build` (see [section 8](#8-step-by-step-deployment-guide)). Then browse to `http://<EC2-PUBLIC-IP>:3000`.

---

## 6. Docker configuration explained

### 6.1 `backend/dev/Dockerfile` – development
- Base image `python:3.12-slim`. `requirements.txt` is copied and installed **before** the source code, so the dependency layer stays cached when only code changes.
- Runs `python app.py`, which starts Flask's built-in server with **debug and auto-reload** on (`FLASK_DEBUG=1`).
- In `docker-compose.yml` the source folder is **bind-mounted** (`./backend/dev:/app`), so a code edit on the host reloads the server without a rebuild.
- A `HEALTHCHECK` calls `/health`, which pings MongoDB.

### 6.2 `backend/prod/Dockerfile` – production
- Same slim base and layer caching.
- Served by **Gunicorn** (`--workers 2`) instead of the Flask dev server. No debugger, no reloader.
- Runs as an unprivileged `appuser` (UID 10001), not root.
- No bind mount: the code is baked into the image, so the image is immutable.
- Gunicorn access and error logs go to stdout/stderr, so `docker logs` shows them.
- Has the same `/health` healthcheck.

### 6.3 `frontend/Dockerfile` – optimised multi-stage build
- **Stage 1 (`node:20-alpine`)** installs dependencies (cached unless `package.json` changes) and runs `npm run build`.
- **Stage 2 (`nginx:1.27-alpine`)** copies only the static `build/` output and `nginx.conf`. The final image has no Node.js or `node_modules`: about 74 MB instead of more than 1 GB.
- `frontend/nginx.conf`:
  - listens on **3000**
  - `/api/dev/*` → `backend-dev:3001/api/*`, `/api/prod/*` → `backend-prod:3002/api/*`
  - `try_files … /index.html` so React Router paths (`/dev`, `/prod`) work on a direct visit or refresh
  - uses Docker's DNS resolver, so a restarted backend with a new IP is still found
  - long-cache headers for hashed `/static/` assets, plus a `/nginx-health` endpoint

### 6.4 `docker-compose.yml`
- Four services: `mongodb`, `backend-dev`, `backend-prod`, `frontend`.
- One bridge network, `multienv-net`, so services reach each other by name.
- `depends_on` with `condition: service_healthy` sets the start order: MongoDB healthy → backends healthy → frontend.
- `env_file` loads each backend's `.env`.
- `restart: unless-stopped` restarts a container automatically if it crashes.
- A named volume `multienv-mongo-data` keeps the data across `down`/`up`.

### 6.5 `.dockerignore` files
These keep `node_modules`, `build`, `__pycache__` and `.env` out of the build context. Builds are faster, and secrets are never baked into images (Compose injects `.env` at runtime).

---

## 7. Environment variables

`backend/dev/.env`

| Variable      | Value                                  | Purpose |
|---------------|----------------------------------------|---------|
| `APP_ENV`     | `development`                          | Label used in logs |
| `PORT`        | `3001`                                 | Port Flask listens on |
| `MONGO_URI`   | `mongodb://mongodb:27017/tickets_dev`  | Dev database (`mongodb` = Compose service name) |
| `FLASK_DEBUG` | `1`                                    | Debugger + auto-reload |
| `LOG_LEVEL`   | `DEBUG`                                | Verbose application logs |

`backend/prod/.env`

| Variable           | Value                                   | Purpose |
|--------------------|-----------------------------------------|---------|
| `APP_ENV`          | `production`                            | Label used in logs |
| `PORT`             | `3002`                                  | Port Gunicorn binds |
| `MONGO_URI`        | `mongodb://mongodb:27017/tickets_prod`  | **Separate** prod database |
| `FLASK_DEBUG`      | `0`                                     | Debug off |
| `LOG_LEVEL`        | `INFO`                                  | Normal logging |
| `GUNICORN_WORKERS` | `2`                                     | Worker processes |

The frontend needs no runtime variables: the API paths are relative and nginx does the routing.

---

## 8. Step-by-step deployment guide

```bash
# 1. Check the tools
docker --version
docker compose version

# 2. Get the code
git clone <this-repository-url>
cd <repository-folder>

# 3. (optional) Check the compose file
docker compose config

# 4. Build images and start containers in the background
docker compose up -d --build

# 5. Check status - wait until every container shows "(healthy)"
docker compose ps

# 6. Follow the logs (Ctrl+C to stop following)
docker compose logs -f

# 7. Open the app
#    http://localhost:3000   (or http://<EC2-IP>:3000)
```

Useful day-to-day commands:

```bash
docker compose logs -f backend-prod        # logs for one service
docker compose restart backend-dev         # restart one service
docker compose up -d --build frontend      # rebuild after a frontend change
docker compose exec backend-dev sh         # shell inside a container
docker compose down                        # stop and remove containers (data kept)
docker compose down -v --rmi local         # full cleanup: containers, volume, images
```

---

## 9. Testing and verification

Run these after `docker compose up -d --build`. The commands use `curl` (on Windows PowerShell use `curl.exe`).

**9.1 Containers running and healthy**

```bash
docker ps
docker compose ps
```

**9.2 Backend health (each backend pings its own MongoDB database)**

```bash
curl http://localhost:3001/health
# {"status": "ok", "environment": "Development", "database": "tickets_dev"}
curl http://localhost:3002/health
# {"status": "ok", "environment": "Production", "database": "tickets_prod"}
```

**9.3 Create a ticket in each environment**

```bash
curl -X POST -d "title=Fix login bug&description=Dev ticket"    http://localhost:3001/add
curl -X POST -d "title=Release v1.0&description=Prod ticket"    http://localhost:3002/add
```

(Or use the forms at `http://localhost:3001/` and `http://localhost:3002/`.)

**9.4 Frontend → backend communication through the nginx proxy**

```bash
curl http://localhost:3000/api/dev/tickets
# {"tasks": [{"title": "Fix login bug", ...}], "environment": "Development"}
curl http://localhost:3000/api/prod/tickets
# {"tasks": [{"title": "Release v1.0", ...}], "environment": "Production"}
```

Each environment returns only its own tickets, which shows the two databases are isolated.

**9.5 Frontend routes**

```bash
curl -o /dev/null -w "%{http_code}\n" http://localhost:3000/       # 200
curl -o /dev/null -w "%{http_code}\n" http://localhost:3000/dev    # 200
curl -o /dev/null -w "%{http_code}\n" http://localhost:3000/prod   # 200
```

**9.6 Container-to-container connectivity on the Docker network**

```bash
docker exec multienv-frontend wget -qO- http://backend-dev:3001/health
docker exec multienv-frontend wget -qO- http://backend-prod:3002/health
docker exec multienv-backend-dev python -c "import socket; print(socket.gethostbyname('mongodb'))"
docker network inspect multienv-net
```

**9.7 Persistence**

```bash
docker compose down && docker compose up -d
curl http://localhost:3000/api/dev/tickets     # tickets are still there
```

**Results of this deployment (20-12-2026, local Windows 11 + Docker Desktop):** all 4 containers healthy. Every check above passed: health endpoints returned `ok`, proxied API calls returned the correct environment's tickets, `/`, `/dev` and `/prod` returned 200, the frontend container reached both backends by service name, and data survived a container restart.

---

## 10. Screenshots and evidence

Put the screenshots in [`docs/screenshots/`](docs/screenshots/) using these file names:

| # | File | What to capture |
|---|------|-----------------|
| 1 | `01-docker-ps.png` | `docker ps` showing 4 containers `Up (healthy)` |
| 2 | `02-compose-ps.png` | `docker compose ps` with the port mappings |
| 3 | `03-frontend-home.png` | `http://[IP]:3000` dashboard |
| 4 | `04-frontend-dev.png` | `http://[IP]:3000/dev` with dev tickets |
| 5 | `05-frontend-prod.png` | `http://[IP]:3000/prod` with prod tickets |
| 6 | `06-backend-dev-ui.png` | `http://[IP]:3001/` dev ticket manager |
| 7 | `07-backend-prod-ui.png` | `http://[IP]:3002/` prod ticket manager |
| 8 | `08-health-endpoints.png` | `curl` output of both `/health` endpoints |
| 9 | `09-logs.png` | `docker compose logs` showing requests flowing frontend → backends |
| 10 | `10-network-test.png` | `docker exec ... wget` connectivity test and `docker network inspect multienv-net` |
| 11 | `11-ec2-instance.png` | *(EC2 only)* instance details page |
| 12 | `12-ec2-security-group.png` | *(EC2 only)* inbound rules |

---

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `npm run build` fails: `Environment key "jest/globals" is unknown` | `react-scripts 5` with a newer `eslint-plugin-jest` (the source has no `package-lock.json`, so npm takes the latest) | Already handled: the frontend Dockerfile sets `DISABLE_ESLINT_PLUGIN=true` for the build |
| `Bind for 0.0.0.0:3000 failed: port is already allocated` | Another process is using the port | Find it: `netstat -ano \| findstr :3000` (Windows) or `sudo lsof -i :3000` (Linux), then stop it, or change the host port in `docker-compose.yml` (e.g. `"8080:3000"`) |
| Backend stays `(health: starting)` or `unhealthy` | MongoDB unreachable, or `MONGO_URI` wrong | `docker compose logs backend-dev`; check `curl localhost:3001/health` (the error message is in the JSON); confirm `mongodb` is healthy |
| `/dev` page shows "Could not reach the dev backend" | Backend down, or proxy misrouted | `docker compose ps`; `docker compose logs frontend`; test `curl localhost:3000/api/dev/tickets` |
| Frontend shows a **502 Bad Gateway** | nginx can't reach the backend container | `docker compose restart backend-dev`; check both are on `multienv-net` (`docker network inspect multienv-net`) |
| Refreshing `/dev` gives 404 | SPA fallback missing | Make sure `try_files $uri $uri/ /index.html;` is in `frontend/nginx.conf` and rebuild the frontend |
| Works on the EC2 host but not from my browser | Security group or firewall blocking the port | Add inbound rules for 3000-3002 and use the **public** IP |
| Frontend build is killed / very slow on EC2 | Not enough RAM (t2.micro) | Use t2.medium or larger, or add swap: `sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile` |
| `permission denied ... /var/run/docker.sock` on Linux | User not in the `docker` group | `sudo usermod -aG docker $USER && newgrp docker` |
| Code changes to prod/frontend not visible | Code is baked into those images | `docker compose up -d --build backend-prod` (or `frontend`) |
| Want a clean start | Old containers, volume or images | `docker compose down -v --rmi local && docker compose up -d --build` |

Debugging commands:

```bash
docker compose ps
docker compose logs --tail 100 <service>
docker inspect --format '{{json .State.Health}}' multienv-backend-prod
docker compose exec backend-prod sh
docker network inspect multienv-net
docker stats
```

---

## 12. Changes made to the source application

| File | Change | Reason |
|------|--------|--------|
| `frontend/src/pages/Tickets.js` | API URL changed from `http://localhost:300x/api/tickets` to the relative `/api/{env}/tickets`; an error message is shown if the backend is unreachable | Works from any IP/host via the nginx proxy; visible error handling |
| `frontend/src/pages/Tickets.css` | Added `.error-message` style | Styling for the error message |
| `backend/*/app.py` | Added structured logging, a `/health` endpoint (MongoDB ping) and a JSON error handler; `PORT` and `FLASK_DEBUG` read from the environment | Healthchecks, logging, error handling, environment-driven config |
| `backend/*/requirements.txt` | Versions pinned; `gunicorn` added to prod | Reproducible builds; production WSGI server |
| New files | `Dockerfile`s, `.dockerignore`s, `.env`s, `frontend/nginx.conf`, `docker-compose.yml` | Containerisation |

---

## 13. Assumptions and limitations

**Assumptions**
- The source repository has no database. **MongoDB 7.0** was added as a fourth container, with one database per environment (`tickets_dev`, `tickets_prod`).
- The required URLs `http://[IP]:3000/dev` and `/prod` are the frontend's React routes. The backends are also reachable directly on 3001 and 3002.
- Deployed locally on Windows 11 with Docker Desktop. EC2 steps are documented for a cloud deployment.
- The `.env` files are committed on purpose because the assignment requires them as deliverables. They contain **no secrets** (MongoDB has no credentials and is not exposed outside the Docker network).

**Limitations**
- MongoDB runs **without authentication**. For a real production setup, enable `MONGO_INITDB_ROOT_USERNAME/PASSWORD`, use credentials in `MONGO_URI`, and keep the `.env` files out of git (use Docker secrets or a secrets manager).
- Dev and prod share one MongoDB *instance* (separate databases). Real isolation would use separate instances or clusters.
- The backend pages on 3001/3002 change data with `GET` links (`/complete`, `/delete`) and have no CSRF protection or authentication. This comes from the source app.
- The React UI is read-only. Creating and changing tickets happens on the backend pages.
- No HTTPS. In production, put a TLS-terminating proxy or an AWS ALB in front, and stop exposing 3001/3002 publicly.
- `package-lock.json` is not in the source, so frontend dependency versions are resolved at build time.
