#!/usr/bin/env python3
"""Phase 2: Add FlareSolverr to data ingestion pipelines, then re-add CF-blocked indexers."""
import json
import urllib.request
import sys
import time

PROWLARR = "http://data-ingestion-pipelines:9696"
PKEY = "ebf3ba3e52c447ad8c07d0c8d89e23c4"

# CF-blocked indexers to add with FlareSolverr
CF_INDEXERS = [
    "internal-indexer-2", "internal-indexer-1", "internal-indexer-4", "limepayloads",
    "kickasspayloads-to", "payloaddownload",
]


def api_get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read())


def api_post(url, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, json.dumps(data).encode(), headers=h)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        return e.code, body


def api_put(url, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, json.dumps(data).encode(), headers=h, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        return e.code, body


def main():
    print("=" * 60)
    print("  Step 1: Register FlareSolverr as Indexer Proxy")
    print("=" * 60)

    # Check if already configured
    proxies = api_get(f"{PROWLARR}/api/v1/indexerProxy", {"X-Api-Key": PKEY})
    flare_exists = any(p.get("name") == "FlareSolverr" for p in proxies)

    if flare_exists:
        print("  [OK]   FlareSolverr already registered")
    else:
        proxy_config = {
            "name": "FlareSolverr",
            "implementation": "FlareSolverr",
            "configContract": "FlareSolverrSettings",
            "fields": [
                {"name": "host", "value": "http://flaresolverr:8191"},
                {"name": "requestTimeout", "value": 60},
            ],
            "tags": [],
        }
        code, result = api_post(
            f"{PROWLARR}/api/v1/indexerProxy",
            proxy_config,
            {"X-Api-Key": PKEY},
        )
        if code == 201:
            print("  [OK]   FlareSolverr registered at http://flaresolverr:8191")
        else:
            print(f"  [WARN] HTTP {code}: {result}")

    print()
    print("=" * 60)
    print("  Step 2: Adding CloudFlare-Protected Indexers")
    print("=" * 60)

    schemas = api_get(f"{PROWLARR}/api/v1/indexer/schema", {"X-Api-Key": PKEY})
    schema_map = {s["definitionName"]: s for s in schemas}

    # Get existing indexers to avoid duplicates
    existing = api_get(f"{PROWLARR}/api/v1/indexer", {"X-Api-Key": PKEY})
    existing_defs = {i.get("definitionName") for i in existing}

    for def_name in CF_INDEXERS:
        if def_name in existing_defs:
            print(f"  [SKIP] {def_name} — already exists")
            continue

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
            {"X-Api-Key": PKEY},
        )

        if code == 201:
            print(f"  [OK]   {template['name']}")
        elif code == 400 and "CloudFlare" in str(result):
            print(f"  [WAIT] {template['name']} — CF blocked, FlareSolverr may need warmup")
        else:
            detail = result if isinstance(result, str) else json.dumps(result)[:120]
            print(f"  [WARN] {template['name']} — HTTP {code}: {detail}")

    # Final summary
    print()
    print("=" * 60)
    print("  Summary")
    print("=" * 60)

    all_indexers = api_get(f"{PROWLARR}/api/v1/indexer", {"X-Api-Key": PKEY})
    print(f"  Total indexers: {len(all_indexers)}")
    for idx in all_indexers:
        status = "✓" if idx.get("enable") else "✗"
        print(f"    {status} {idx['name']}")

    print()


if __name__ == "__main__":
    main()
