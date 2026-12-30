# Deteksi jenis project; web/HTML dibungkus jadi app WebView
import os, shutil, zipfile, json
from xml.sax.saxutils import escape

job, typ = os.environ["JOB"], os.environ["TYPE"]
name, url = os.environ["NAME"], os.environ.get("URL", "")
jd = f"jobs/{job}"
src = os.path.abspath("src")
kind, work, assets = "gradle", None, None

if typ == "zip":
    zipfile.ZipFile(f"{jd}/src.zip").extractall(src)
    found = {}
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "build", "__MACOSX")]
        for key, f in (("flutter", "pubspec.yaml"), ("gradle", "settings.gradle"), ("gradle", "settings.gradle.kts"), ("html", "index.html")):
            if f in files:
                found.setdefault(key, root)
    if "flutter" in found:
        kind, work = "flutter", found["flutter"]
    elif "gradle" in found:
        work = found["gradle"]
    elif "html" in found:
        assets, url = found["html"], "file:///android_asset/index.html"
    else:
        raise SystemExit("Zip harus berisi Flutter, Android Gradle, atau index.html")

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)

if work is None:
    work = os.path.abspath("web")
    pkg = "com.rayz.app" + "".join(c for c in job if c.isdigit())[-8:]
    main = f"{work}/app/src/main"
    write(f"{work}/settings.gradle", "pluginManagement{repositories{google();mavenCentral();gradlePluginPortal()}}\ndependencyResolutionManagement{repositories{google();mavenCentral()}}\ninclude ':app'\n")
    write(f"{work}/build.gradle", "plugins{id 'com.android.application' version '8.5.2' apply false}\n")
    write(f"{work}/app/build.gradle", f"plugins{{id 'com.android.application'}}\nandroid{{namespace '{pkg}'\ncompileSdk 34\ndefaultConfig{{applicationId '{pkg}'\nminSdk 23\ntargetSdk 34\nversionCode 1\nversionName '1.0'}}}}\n")
    label = escape(name).replace("\\", "").replace("'", "\\'").replace('"', '\\"')
    write(f"{main}/res/values/strings.xml", f'<resources><string name="app_name">"{label}"</string></resources>')
    icon = ""
    if os.path.exists(f"{jd}/icon.jpg"):
        os.makedirs(f"{main}/res/drawable", exist_ok=True)
        shutil.copy(f"{jd}/icon.jpg", f"{main}/res/drawable/icon.jpg")
        icon = 'android:icon="@drawable/icon"'
    write(f"{main}/AndroidManifest.xml", f'''<manifest xmlns:android="http://schemas.android.com/apk/res/android">
<uses-permission android:name="android.permission.INTERNET"/>
<application android:label="@string/app_name" {icon} android:usesCleartextTraffic="true" android:theme="@android:style/Theme.Material.Light.NoActionBar">
<activity android:name=".MainActivity" android:exported="true" android:configChanges="orientation|screenSize|keyboardHidden">
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
</activity></application></manifest>''')
    write(f"{main}/java/{pkg.replace('.', '/')}/MainActivity.java", f'''package {pkg};
import android.app.Activity;
import android.os.Bundle;
import android.webkit.*;
public class MainActivity extends Activity {{
  WebView w;
  protected void onCreate(Bundle b) {{
    super.onCreate(b);
    w = new WebView(this);
    w.getSettings().setJavaScriptEnabled(true);
    w.getSettings().setDomStorageEnabled(true);
    w.getSettings().setAllowFileAccess(true);
    w.setWebViewClient(new WebViewClient());
    setContentView(w);
    w.loadUrl({json.dumps(url)});
  }}
  public void onBackPressed() {{ if (w.canGoBack()) w.goBack(); else super.onBackPressed(); }}
}}''')
    if assets:
        shutil.copytree(assets, f"{main}/assets", dirs_exist_ok=True)

with open(os.environ["GITHUB_ENV"], "a") as f:
    f.write(f"KIND={kind}\nDIR={work}\n")
