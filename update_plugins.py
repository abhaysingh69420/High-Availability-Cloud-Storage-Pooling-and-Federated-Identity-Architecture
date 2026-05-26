#!/usr/bin/env python3
import os
import shutil
import urllib.request
import zipfile
import subprocess
import time
import json
import ssl

# Remote plugin target directory
PLUGIN_DIR = "/opt/media-server/config/data-streaming-portal/plugins"

PLUGINS = {
    "File_Transformation": "https://github.com/IAmParadox27/data-streaming-portal-plugin-file-transformation/releases/download/2.5.9.0/Release-10.11.8.zip",
    "Media_Bar": "https://github.com/IAmParadox27/data-streaming-portal-plugin-media-bar/releases/download/2.4.10.0/Release-10.11.8.zip",
    "Plugin_Pages": "https://github.com/IAmParadox27/data-streaming-portal-plugin-pages/releases/download/2.4.9.0/Release-10.11.8.zip",
    "Home_Screen_Sections": "https://github.com/IAmParadox27/data-streaming-portal-plugin-home-sections/releases/download/2.5.9.0/Release-10.11.8.zip"
}

def run_cmd(cmd):
    print(f"Executing: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error: {res.stderr}")
    return res.returncode, res.stdout

def main():
    print("=== Stopping open-source data streaming portal ===")
    run_cmd(["docker", "stop", "data-streaming-portal"])

    for name, url in PLUGINS.items():
        target_path = os.path.join(PLUGIN_DIR, name)
        print(f"\n=== Installing {name} ===")
        
        # Clean existing folder
        if os.path.exists(target_path):
            print(f"Cleaning existing directory: {target_path}")
            shutil.rmtree(target_path)
            
        os.makedirs(target_path, exist_ok=True)
        
        # Download zip
        tmp_zip = f"/tmp/{name}.zip"
        print(f"Downloading: {url} -> {tmp_zip}")
        try:
            urllib.request.urlretrieve(url, tmp_zip)
        except Exception as e:
            print(f"Failed to download {name}: {e}")
            continue
            
        # Extract zip
        print(f"Extracting to: {target_path}")
        try:
            with zipfile.ZipFile(tmp_zip, 'r') as zip_ref:
                zip_ref.extractall(target_path)
            print(f"Successfully extracted {name}")
        except Exception as e:
            print(f"Failed to extract {name}: {e}")
        finally:
            if os.path.exists(tmp_zip):
                os.remove(tmp_zip)

    # Set correct permissions
    print("\n=== Setting permissions to 1000:1000 ===")
    run_cmd(["chown", "-R", "1000:1000", PLUGIN_DIR])

    print("\n=== Starting open-source data streaming portal ===")
    run_cmd(["docker", "start", "data-streaming-portal"])

    # Wait for open-source data streaming portal to start
    print("Waiting for open-source data streaming portal to start up...")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    started = False
    for i in range(20):
        try:
            req = urllib.request.Request("http://localhost:8096/System/Info/Public")
            with urllib.request.urlopen(req, context=ctx, timeout=3) as resp:
                if resp.getcode() == 200:
                    print("open-source data streaming portal is UP and running!")
                    started = True
                    break
        except Exception:
            pass
        print("  Still waiting...")
        time.sleep(3)

    if not started:
        print("open-source data streaming portal start check timed out, checking docker logs...")
        run_cmd(["docker", "logs", "data-streaming-portal", "--tail", "20"])
        return

    # Verify plugins loaded
    print("\n=== Verifying loaded plugins ===")
    try:
        # Authenticate
        auth_url = "http://localhost:8096/Users/AuthenticateByName"
        auth_data = json.dumps({"Username": "admin", "Pw": "admin"}).encode()
        req = urllib.request.Request(
            auth_url,
            auth_data,
            {
                "Content-Type": "application/json",
                "X-Emby-Authorization": 'MediaBrowser Client="VerificationScript", Device="Server", DeviceId="verify", Version="1.0"'
            },
            method="POST"
        )
        with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
            auth_res = json.loads(resp.read().decode())
            token=<YOUR_OIDC_SECRET_HERE>
            
        # Get Plugins
        plugins_url = "http://localhost:8096/Plugins"
        req_p = urllib.request.Request(plugins_url, headers={"X-Emby-Token": token})
        with urllib.request.urlopen(req_p, context=ctx, timeout=10) as resp:
            plugins = json.loads(resp.read().decode())
            
        print("Loaded non-default plugins:")
        for p in plugins:
            if p.get("Name") not in ["AudioDB", "MusicBrainz", "OMDb", "Studio Images", "TMDb"]:
                print(f"  - {p.get('Name')}: v{p.get('Version')} ({p.get('Status')})")
    except Exception as e:
        print(f"Could not verify plugins via API: {e}")

if __name__ == "__main__":
    main()
