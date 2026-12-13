import json, shutil, subprocess
from pathlib import Path
from PIL import Image
JOB=Path("/job"); meta=json.loads((JOB/"metadata.json").read_text()); name=meta["app_name"]
def make_icon(source,res):
    img=Image.open(source).convert("RGBA")
    for folder,size in [("mipmap-mdpi",48),("mipmap-hdpi",72),("mipmap-xhdpi",96),("mipmap-xxhdpi",144),("mipmap-xxxhdpi",192)]:
        out=res/folder;out.mkdir(parents=True,exist_ok=True);img.resize((size,size),Image.Resampling.LANCZOS).save(out/"ic_launcher.png")
if meta["html_mode"]:
    project=JOB/"html-project"; app=project/"app"
    (app/"src/main/assets").mkdir(parents=True);(app/"src/main/java/com/chill/apk").mkdir(parents=True);(app/"src/main/res/values").mkdir(parents=True)
    (app/"src/main/assets/index.html").write_bytes((project/"index.html").read_bytes())
    (project/"settings.gradle").write_text("pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }; dependencyResolutionManagement { repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS); repositories { google(); mavenCentral() } }; rootProject.name='GeneratedApp'; include ':app'")
    (project/"build.gradle").write_text("plugins { id 'com.android.application' version '8.7.3' apply false }")
    (project/"gradle.properties").write_text("org.gradle.jvmargs=-Xmx2g -Dfile.encoding=UTF-8\nandroid.useAndroidX=true\n")
    (app/"build.gradle").write_text("plugins { id 'com.android.application' }; android { namespace 'com.chill.apk'; compileSdk 35; defaultConfig { applicationId 'com.chill.apk'; minSdk 23; targetSdk 35; versionCode 1; versionName '1.0' } }")
    manifest='<manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:theme="@android:style/Theme.Material.Light.NoActionBar" android:label="'+name.replace('&','&amp;')+'"><activity android:name=".MainActivity" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter></activity></application></manifest>'
    (app/"src/main/AndroidManifest.xml").write_text(manifest)
    (app/"src/main/java/com/chill/apk/MainActivity.java").write_text('package com.chill.apk; import android.app.Activity; import android.os.Bundle; import android.webkit.WebView; import android.webkit.WebViewClient; public class MainActivity extends Activity { public void onCreate(Bundle b){super.onCreate(b); WebView w=new WebView(this); w.setWebViewClient(new WebViewClient()); w.getSettings().setJavaScriptEnabled(true); setContentView(w); w.loadUrl("file:///android_asset/index.html"); } }')
    (app/"src/main/res/values/strings.xml").write_text('<resources><string name="app_name">'+name.replace('&','&amp;')+'</string></resources>')
    if (JOB/"custom-icon").exists(): make_icon(JOB/"custom-icon",app/"src/main/res")
else:
    candidates=[JOB/"project"]+[p for p in (JOB/"project").iterdir() if p.is_dir()]
    project=next((p for p in candidates if (p/"settings.gradle").exists() or (p/"settings.gradle.kts").exists()),None)
    if project is None: raise RuntimeError("Gradle project root not found.")
    for mf in project.glob("**/src/main/AndroidManifest.xml"):
        txt=mf.read_text(errors="ignore").replace('android:label="@string/app_name"','android:label="'+name+'"');mf.write_text(txt)
    if (JOB/"custom-icon").exists():
        resdirs=list(project.glob("**/src/main/res"))
        if resdirs: make_icon(JOB/"custom-icon",resdirs[0])
subprocess.run(["gradle","--no-daemon","assembleDebug"],cwd=project,check=True,timeout=1600)
apks=list(project.glob("**/build/outputs/apk/debug/*.apk"))
if not apks: raise RuntimeError("No debug APK was produced.")
shutil.copy2(apks[0],JOB/"output.apk")
