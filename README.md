# APK Builder Website

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Build Worker](https://github.com/window1686767-star/Chilllauncher67/actions/workflows/build-and-publish.yml/badge.svg)](https://github.com/window1686767-star/Chilllauncher67/actions/workflows/build-and-publish.yml)

A self-hosted web interface for compiling Android Gradle ZIP projects or packaging a single HTML file into a basic WebView APK.

**Repository:** https://github.com/window1686767-star/Chilllauncher67

## Features

- Upload an Android Gradle project (as ZIP) and get a debug APK
- Or upload a single HTML file → automatically packaged into a simple WebView APK
- Clean web UI
- Builds run inside an isolated Docker container
- Configurable upload size limits and build timeout
- Docker image is automatically built and published by GitHub Actions

## Docker Image

The worker image is published to GitHub Container Registry:

```bash
docker pull ghcr.io/window1686767-star/apk-builder-worker:latest
```

## Quick Start (Ubuntu VPS)

**Requirements:** Ubuntu 22.04/24.04, Docker Engine, Python 3.11+, ≥ 4 cores / 8 GB RAM recommended.

```bash
# 1. Clone the repository
git clone https://github.com/window1686767-star/Chilllauncher67.git
cd Chilllauncher67

# 2. Pull (or build) the Android worker image
docker pull ghcr.io/window1686767-star/apk-builder-worker:latest
# or build locally:
# docker build -t apk-builder-worker:latest ./worker

# 3. Set up the Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 4. Create jobs directory
sudo mkdir -p /opt/apk-builder/jobs
sudo chown -R $USER:$USER /opt/apk-builder

# 5. Run the API (point to the published image if desired)
export WORKER_IMAGE=ghcr.io/window1686767-star/apk-builder-worker:latest
DATA_DIR=/opt/apk-builder/jobs uvicorn web.main:app --host 0.0.0.0 --port 8000
```

Open `http://YOUR_SERVER_IP:8000`.

For production, put Nginx or Caddy in front with HTTPS.

## Important Notes

- Default limits: 100 MB upload, 500 MB extracted, 30-minute build timeout
- The server **must** have Docker available
- Gradle downloads dependencies from the internet — keep network access for the worker
- Uploaded Gradle scripts can execute arbitrary code during the build.  
  **Do not** expose this as an unrestricted public service without proper isolation, authentication, rate limiting, and cleanup
- This is a starter project (no user accounts, no queue persistence, no automatic job cleanup)
- Output APKs are **debug** builds for testing / sideloading only (not Play Store ready)

## License

MIT
