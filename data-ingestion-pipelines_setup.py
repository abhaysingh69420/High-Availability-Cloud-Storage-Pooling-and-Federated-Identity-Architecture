#!/usr/bin/env python3
"""Add Data ingestion pipelinesBlackhole download client to all Automated metadata processing services/Automated metadata processing services instances."""
import json
import urllib.request

INSTANCES = [
    ("Automated metadata processing services-1080p", "automated-metadata-processing-services-1080p", 7878, "a5c568ffc6044aaca3af133a7e6453cf"),
    ("Automated metadata processing services-4K",    "automated-metadata-processing-services-4k",    7878, "141af98a013a49ef890d171bca3203e4"),
    ("Automated metadata processing services-Max",   "automated-metadata-processing-services-max",   7878, "aa26e5c89e64426189e0d2fe2d2d5c1b"),
    ("Automated metadata processing services-1080p", "automated-metadata-processing-services-1080p", 8989, "956b868f279a44b7a2f9d222f4aec707"),
    ("Automated metadata processing services-4K",    "automated-metadata-processing-services-4k",    8989, "2431f50b36ce4710b455863ce1a67882"),
    ("Automated metadata processing services-Max",   "automated-metadata-processing-services-max",   8989, "ac15147060634b89b3232d9f896b57ed"),
]


def main():
    print("=" * 60)
    print("  Adding Data ingestion pipelines Blackhole Download Client")
    print("=" * 60)

    data-ingestion-pipelines_config = {
        "enable": True,
        "protocol": "data-ingestion-pipelines",
        "priority": 1,
        "removeCompletedDownloads": False,
        "removeFailedDownloads": False,
        "name": "Remote object storage Data ingestion pipelines Blackhole",
        "implementation": "Data ingestion pipelinesBlackhole",
        "configContract": "Data ingestion pipelinesBlackholeSettings",
        "fields": [
            {"name": "archiveFolder", "value": "/ingest_spool"},
            {"name": "watchFolder", "value": "/mnt/media/remote-object-storage_mount"},
        ],
    }

    for name, host, port, key in INSTANCES:
        url = f"http://{host}:{port}/api/v3/downloadclient"
        body = json.dumps(data-ingestion-pipelines_config).encode()
        headers = {
            "Content-Type": "application/json",
            "X-Api-Key": key,
        }
        req = urllib.request.Request(url, body, headers, method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            print(f"  [OK] {name}: Data ingestion pipelines Blackhole added")
        except urllib.error.HTTPError as e:
            detail = e.read().decode()[:100]
            print(f"  [WARN] {name}: HTTP {e.code} — {detail}")

    print()
    print("  All Arr instances now have BOTH download clients:")
    print("    • Remote object storage Blackhole (payloads: .payload/.streamlink)")
    print("    • Remote object storage Data ingestion pipelines Blackhole (data-ingestion-pipelines: .archive)")
    print()


if __name__ == "__main__":
    main()
