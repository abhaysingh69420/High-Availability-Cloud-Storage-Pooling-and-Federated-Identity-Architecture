#!/usr/bin/env python3
"""Configure data ingestion pipelines indexers + Automated metadata processing services/Automated metadata processing services download clients via API."""
import json
import urllib.request
import sys
import time

PROWLARR = "http://data-ingestion-pipelines:9696"
PKEY = "ebf3ba3e52c447ad8c07d0c8d89e23c4"

JELLYFIN = "http://data-streaming-portal:8096"

# Indexers to add (definitionName as shown in data ingestion pipelines schema)
INDEXERS = [
    "internal-indexer-2", "internal-indexer-1", "internal-indexer-3", "internal-indexer-4", "limepayloads",
    "internal-indexer-6", "kickasspayloads-to", "payloaddownload", "PayloadsCSV",
]

# Automated metadata processing services/Automated metadata processing services instances
RADARRS = [
    ("Automated metadata processing services-1080p", "automated-metadata-processing-services-1080p", 7878, "a5c568ffc6044aaca3af133a7e6453cf"),
    ("Automated metadata processing services-4K",    "automated-metadata-processing-services-4k",    7878, "141af98a013a49ef890d171bca3203e4"),
    ("Automated metadata processing services-Max",   "automated-metadata-processing-services-max",   7878, "aa26e5c89e64426189e0d2fe2d2d5c1b"),
]

SONARRS = [
    ("Automated metadata processing services-1080p", "automated-metadata-processing-services-1080p", 8989, "956b868f279a44b7a2f9d222f4aec707"),
    ("Automated metadata processing services-4K",    "automated-metadata-processing-services-4k",    8989, "2431f50b36ce4710b455863ce1a67882"),
    ("Automated metadata processing services-Max",   "automated-metadata-processing-services-max",   8989, "ac15147060634b89b3232d9f896b57ed"),
]


def api_get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def api_post(url, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, json.dumps(data).encode(), headers=h)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:200]
        return e.code, body


def setup_indexers():
    print("=" * 60)
    print("  Step 1: Adding Indexers to data ingestion pipelines")
    print("=" * 60)

    schemas = api_get(f"{PROWLARR}/api/v1/indexer/schema", {"X-Api-Key": PKEY})
    schema_map = {s["definitionName"]: s for s in schemas}

    for def_name in INDEXERS:
        if def_name not in schema_map:
            print(f"  [SKIP] {def_name} — not in schema")
            continue

        template = schema_map[def_name].copy()
        template["enable"] = True
        template["appProfileId"] = 1
        template["priority"] = 25
        template["name"] = template.get("name", def_name)
        template.pop("id", None)

        code, result = api_post(
            f"{PROWLARR}/api/v1/indexer",
            template,
            {"X-Api-Key": PKEY}
        )

        if code == 201:
            print(f"  [OK]   {template['name']}")
        else:
            detail = result if isinstance(result, str) else json.dumps(result)[:100]
            print(f"  [WARN] {template['name']} — HTTP {code}: {detail}")


def setup_download_clients():
    print()
    print("=" * 60)
    print("  Step 2: Adding Blackhole Download Client")
    print("=" * 60)

    ingest_spool_config = {
        "enable": True,
        "protocol": "payload",
        "priority": 1,
        "removeCompletedDownloads": False,
        "removeFailedDownloads": False,
        "name": "Remote object storage Blackhole",
        "implementation": "PayloadIngest",
        "configContract": "PayloadIngestSettings",
        "fields": [
            {"name": "payloadFolder", "value": "/ingest_spool"},
            {"name": "watchFolder", "value": "/mnt/media/remote-object-storage_mount"},
            {"name": "saveStreamlinkFiles", "value": True},
            {"name": "streamlinkFileExtension", "value": ".streamlink"},
            {"name": "readOnly", "value": True},
        ],
    }

    for name, host, port, key in RADARRS + SONARRS:
        api_ver = "v3"
        url = f"http://{host}:{port}/api/{api_ver}/downloadclient"
        code, result = api_post(url, ingest_spool_config, {"X-Api-Key": key})
        if code == 201:
            print(f"  [OK]   {name}: Blackhole added")
        else:
            detail = result if isinstance(result, str) else json.dumps(result)[:100]
            print(f"  [WARN] {name}: HTTP {code} — {detail}")


def disable_transcoding():
    print()
    print("=" * 60)
    print("  Step 3: Limiting open-source data streaming portal Transcoding")
    print("=" * 60)

    # Auth
    auth_data = json.dumps({"Username": "admin", "Pw": "admin"}).encode()
    req = urllib.request.Request(
        f"{JELLYFIN}/Users/AuthenticateByName",
        auth_data,
        {
            "Content-Type": "application/json",
            "X-Emby-Authorization": 'MediaBrowser Client="Setup", Device="Server", DeviceId="setup", Version="1.0"',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            token=<YOUR_OIDC_SECRET_HERE>
    except Exception as e:
        print(f"  [WARN] Could not auth to open-source data streaming portal: {e}")
        return

    enc_config = {
        "EncodingThreadCount": 0,
        "TranscodingTempPath": "/config/transcodes",
        "HardwareAccelerationType": "",
        "AllowHevcEncoding": False,
        "AllowAv1Encoding": False,
        "EnableThrottling": True,
        "ThrottleDelaySeconds": 180,
        "EnableTonemapping": False,
        "DownMixAudioBoost": 2,
        "MaxMuxingQueueSize": 2048,
    }

    code, result = api_post(
        f"{JELLYFIN}/System/Configuration/encoding",
        enc_config,
        {"X-Emby-Token": token},
    )
    if code in (200, 204):
        print("  [OK]   Transcoding limited (Direct Play preferred)")
    else:
        print(f"  [WARN] HTTP {code}")


if __name__ == "__main__":
    setup_indexers()
    setup_download_clients()
    disable_transcoding()

    print()
    print("=" * 60)
    print("  ✅ Pipeline Fully Configured!")
    print("=" * 60)
    print()
    print("  Request → Automated metadata processing services/Automated metadata processing services → data ingestion pipelines (indexers)")
    print("  → Blackhole .payload → Remote object storage Uploader → Remote object storage API")
    print("  → Remote object storage Media Center (.strm) → strm-router → open-source data streaming portal")
    print()
