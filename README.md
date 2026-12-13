# APK Builder Website

A self-hosted web interface for compiling Android Gradle ZIP projects or packaging one HTML file into a basic WebView APK.

## Deploy on an Ubuntu VPS

Requirements: Ubuntu 22.04/24.04, Docker Engine, Python 3.11+, public domain (recommended), and enough RAM/disk. A 4-core / 8 GB RAM VPS is a reasonable starting point; larger builds need more.

1. Upload this folder to your VPS or clone your GitHub repository.
2. Build the Android build image:
   `docker build -t apk-builder-worker:latest ./worker`
3. Install and run the website:
   ```
   python3 -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   sudo mkdir -p /opt/apk-builder/jobs
   sudo chown -R $USER:$USER /opt/apk-builder
   DATA_DIR=/opt/apk-builder/jobs uvicorn web.main:app --host 0.0.0.0 --port 8000
   ```
4. Open `http://YOUR_SERVER_IP:8000`.
5. For a public production site, put Nginx/Caddy and HTTPS in front of port 8000.

## GitHub

Push this folder to a GitHub repository. GitHub stores and versions the source; the VPS runs the website and builds. GitHub Pages alone cannot run the Python API or Android Gradle compiler.

## Important

- Default upload cap: 100 MB; extracted ZIP cap: 500 MB; build timeout: 30 minutes.
- The server must have Docker available. The API invokes a separate build container.
- Gradle needs network access to download dependencies; do not disable worker networking unless all dependencies are pre-cached.
- Uploaded Gradle scripts execute code during builds. Do not expose this as an unrestricted public service. For public use, isolate each build on disposable VMs, restrict network egress, enforce quotas, authenticate users, rate-limit, scan uploads, and clean old jobs.
- This starter has no user accounts, payment system, queue persistence, or automatic cleanup. Build status is lost if the API process restarts.
- The description is stored as metadata; Android launchers do not show a standard app description.
- Outputs are debug APKs for testing/manual installation, not Play Store release packages.
