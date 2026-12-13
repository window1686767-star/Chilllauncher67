import os, re, uuid, json, shutil, zipfile, subprocess, threading, time
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

DATA = Path(os.getenv("DATA_DIR", "/opt/apk-builder/jobs")).resolve()
WORKER_IMAGE = os.getenv("WORKER_IMAGE", "apk-builder-worker:latest")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "100"))
TIMEOUT = int(os.getenv("BUILD_TIMEOUT_SECONDS", "1800"))
DATA.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="APK Builder")
app.mount("/static", StaticFiles(directory="static"), name="static")
jobs = {}
lock = threading.Lock()

def safe_name(s):
    return re.sub(r"[^A-Za-z0-9 _-]", "", s).strip()[:40] or "MyApp"

def update_job(job_id, **kwargs):
    with lock:
        jobs.setdefault(job_id, {"status":"queued","message":"Queued"})
        jobs[job_id].update(kwargs)

def build_job(job_id, job_dir):
    update_job(job_id, status="building", message="Building APK. This can take several minutes.")
    try:
        cmd = ["docker","run","--rm","--memory=5g","--cpus=3","--pids-limit=256",
               "-v",f"{job_dir}:/job", WORKER_IMAGE, "python3", "/worker/build.py"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
        apk = job_dir / "output.apk"
        if result.returncode != 0 or not apk.exists():
            detail = (result.stderr or result.stdout or "Unknown build error")[-1800:]
            update_job(job_id, status="failed", message="Build failed. Check that your ZIP is a valid Android Gradle project.", detail=detail)
        else:
            update_job(job_id, status="complete", message="APK is ready.", filename=apk.name)
    except subprocess.TimeoutExpired:
        update_job(job_id, status="failed", message="Build timed out. Try a smaller project.")
    except Exception as e:
        update_job(job_id, status="failed", message=str(e)[:1000])

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("static/index.html").read_text(encoding="utf-8")

@app.post("/api/build")
async def submit_build(background: BackgroundTasks,
    app_name: str = Form(...), description: str = Form(""),
    source: UploadFile = File(...), icon: UploadFile | None = File(None)):
    name = safe_name(app_name)
    filename = (source.filename or "").lower()
    if not (filename.endswith(".zip") or filename.endswith(".html") or filename.endswith(".htm")):
        raise HTTPException(400, "Upload an Android project ZIP or one HTML file.")
    job_id = uuid.uuid4().hex
    job_dir = DATA / job_id
    job_dir.mkdir(parents=True)
    raw = await source.read((MAX_UPLOAD_MB * 1024 * 1024) + 1)
    if len(raw) > MAX_UPLOAD_MB * 1024 * 1024:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(413, f"Upload limit is {MAX_UPLOAD_MB} MB.")
    is_html = filename.endswith((".html",".htm"))
    (job_dir / "metadata.json").write_text(json.dumps({
        "app_name": name, "description": description[:500],
        "has_icon": icon is not None, "html_mode": is_html
    }))
    if is_html:
        project = job_dir / "html-project"
        project.mkdir()
        (project / "index.html").write_bytes(raw)
    else:
        zpath = job_dir / "source.zip"
        zpath.write_bytes(raw)
        try:
            with zipfile.ZipFile(zpath) as z:
                total = 0
                for info in z.infolist():
                    p = Path(info.filename)
                    if p.is_absolute() or ".." in p.parts:
                        raise ValueError("Unsafe ZIP path")
                    total += info.file_size
                    if total > 500 * 1024 * 1024:
                        raise ValueError("ZIP expands beyond 500 MB")
                z.extractall(job_dir / "project")
            roots = [job_dir/"project"] + [p for p in (job_dir/"project").iterdir() if p.is_dir()]
            if not any((p/"settings.gradle").exists() or (p/"settings.gradle.kts").exists() for p in roots):
                raise ValueError("ZIP must contain settings.gradle or settings.gradle.kts at its project root.")
        except Exception as e:
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(400, f"Invalid project ZIP: {e}")
    if icon:
        if not (icon.filename or "").lower().endswith((".png",".jpg",".jpeg")):
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(400, "Icon must be PNG or JPG.")
        icon_bytes = await icon.read(5 * 1024 * 1024 + 1)
        if len(icon_bytes) > 5 * 1024 * 1024:
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(413, "Icon must be under 5 MB.")
        (job_dir/"custom-icon").write_bytes(icon_bytes)
    update_job(job_id, status="queued", message="Your build has been queued.")
    background.add_task(build_job, job_id, job_dir)
    return {"job_id":job_id}

@app.get("/api/status/{job_id}")
def status(job_id: str):
    with lock:
        item = jobs.get(job_id)
    if not item:
        raise HTTPException(404, "Build not found or server restarted.")
    return item

@app.get("/api/download/{job_id}")
def download(job_id: str):
    with lock:
        item = jobs.get(job_id)
    if not item or item.get("status") != "complete":
        raise HTTPException(404, "APK is not ready.")
    apk = DATA / job_id / "output.apk"
    if not apk.exists():
        raise HTTPException(404, "APK file has expired or is missing.")
    return FileResponse(apk, filename="app.apk", media_type="application/vnd.android.package-archive")
