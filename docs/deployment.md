# Production Deployment: Vercel Frontend + Ubuntu VPS Backend

This deployment uses Vercel for the React/Vite static frontend and a persistent Ubuntu VPS for FastAPI, SQLite, uploaded videos, and incident evidence. Keep the backend on a host that can reach the configured camera or RTSP network.

## 1. Deploy the frontend to Vercel

1. Push the repository to a private GitHub repository.
2. Import it into Vercel and set **Root Directory** to `frontend`.
3. Add these Production Environment Variables in Vercel:

   ```text
   VITE_API_BASE_URL=https://api.example.com
   VITE_WS_BASE_URL=wss://api.example.com
   ```

   Replace `example.com` with the domain used for the backend. Vite embeds these values at build time; redeploy after changing them.
4. Deploy. `frontend/vercel.json` sets the Vite build, output directory, and client-side route fallback.

Do not configure `VITE_API_BASE_URL` with credentials or secrets. Only the public API origin belongs in frontend variables.

## 2. Prepare the Ubuntu VPS

Install Python 3.11 or 3.12, Nginx, Git, and Certbot. Configure DNS so `api.example.com` resolves to the VPS. Keep port 8000 private; expose only SSH and HTTPS through the firewall.

Clone the repository to a persistent location, such as `/opt/safezone-ai`. Create a virtual environment and install backend dependencies:

```bash
cd /opt/safezone-ai
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
```

Create persistent storage outside any temporary/container filesystem:

```bash
sudo mkdir -p /var/lib/safezone/evidence /var/lib/safezone/uploads
sudo chown -R "$USER":"$USER" /var/lib/safezone
```

The current upload endpoint writes uploaded video files under `sample_data/uploads`; keep the application checkout on persistent storage and include that directory in backups.

## 3. Set backend secrets and runtime configuration

Create `/etc/safezone/safezone.env` on the VPS and restrict access (`sudo chmod 600 /etc/safezone/safezone.env`). Set unique production credentials and a generated signing key:

```bash
openssl rand -hex 32
```

Example environment (replace all example values):

```dotenv
APP_ENV=production
DEBUG=false
SECRET_KEY=<generated-random-secret>
ADMIN_USERNAME=<unique-admin-name>
ADMIN_PASSWORD=<unique-long-admin-password>
VIEWER_USERNAME=<unique-viewer-name>
VIEWER_PASSWORD=<unique-long-viewer-password>
CORS_ORIGINS=https://<your-vercel-domain>
SQLITE_PATH=/var/lib/safezone/safezone.db
EVIDENCE_DIR=/var/lib/safezone/evidence
VISION_MODE=auto
PPE_MODEL_PATH=/opt/safezone-ai/models/<your-compatible-ppe-model>.onnx
```

Do not commit this file or send secrets through chat. If using a custom Vercel domain, use that frontend origin in `CORS_ORIGINS` instead of—or in addition to—the generated Vercel domain.

The workspace does not include PPE weights. Add and verify a compatible PPE model on the VPS before expecting real PPE inference. Without it, the application reports Demo Mode. A remote VPS cannot access a webcam connected to your laptop; use a camera connected to the VPS or a reachable RTSP stream.

## 4. Run FastAPI as a systemd service

Create `/etc/systemd/system/safezone.service`:

```ini
[Unit]
Description=SafeZone AI API
After=network.target

[Service]
User=<linux-user>
Group=<linux-user>
WorkingDirectory=/opt/safezone-ai/backend
EnvironmentFile=/etc/safezone/safezone.env
ExecStart=/opt/safezone-ai/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Start and inspect the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now safezone
sudo systemctl status safezone
curl http://127.0.0.1:8000/api/health
```

The working directory is important: the app imports `app` from `backend/` and environment configuration is also supplied by systemd.

## 5. Reverse proxy the API and WebSocket

Copy `deploy/nginx.safezone.conf.example` to `/etc/nginx/sites-available/safezone`, replace `api.example.com`, enable the site, and check the configuration:

```bash
sudo ln -s /etc/nginx/sites-available/safezone /etc/nginx/sites-enabled/safezone
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d api.example.com
```

Certbot configures HTTPS so Vercel can connect over HTTPS and WSS. Do not serve the evidence directory directly from Nginx; evidence downloads should pass through the authenticated API.

After TLS is configured, verify:

- `https://api.example.com/api/health`
- `https://api.example.com/docs`
- WebSocket `wss://api.example.com/ws/live`

## 6. Production checks and ongoing operations

1. Sign in with the new admin account; never use the development defaults.
2. Confirm dashboard API and WebSocket connectivity.
3. Add a reachable camera or video source, start monitoring, verify telemetry, then stop monitoring.
4. Verify incidents, analytics, authenticated evidence retrieval, and settings persistence.
5. Back up `/var/lib/safezone` and `/opt/safezone-ai/sample_data/uploads`; restrict access to backups.
6. Monitor `sudo journalctl -u safezone` and configure operating-system updates and disk monitoring.

Deployments requiring a production PPE demo are not complete until compatible weights and a real supported camera/video source have been installed and verified on the VPS.
