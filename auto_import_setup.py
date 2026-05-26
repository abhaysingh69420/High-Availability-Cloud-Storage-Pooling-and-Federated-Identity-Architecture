#!/usr/bin/env python3
"""
auto_import_setup.py — Configure Automated metadata processing services/Automated metadata processing services to auto-import popular content
from TMDb and IMDb so open-source data streaming portal users find content already available.

This creates a "Netflix-like" experience where users search inside open-source data streaming portal
and content is already there, ready to play.
"""
import json
import urllib.request
import urllib.error

# ─── Automated metadata processing services instances ───────────────────────────────────────────────────────
RADARRS = [
    {
        "name": "Automated metadata processing services-1080p",
        "host": "automated-metadata-processing-services-1080p",
        "port": 7878,
        "key": "a5c568ffc6044aaca3af133a7e6453cf",
        "quality_profile": 4,  # HD-1080p
        "tmdb_list_type": 2,   # Popular
    },
    {
        "name": "Automated metadata processing services-4K",
        "host": "automated-metadata-processing-services-4k",
        "port": 7878,
        "key": "141af98a013a49ef890d171bca3203e4",
        "quality_profile": 5,  # Ultra-HD
        "tmdb_list_type": 2,   # Popular
    },
    {
        "name": "Automated metadata processing services-Max",
        "host": "automated-metadata-processing-services-max",
        "port": 7878,
        "key": "aa26e5c89e64426189e0d2fe2d2d5c1b",
        "quality_profile": 1,  # Any (highest quality)
        "tmdb_list_type": 3,   # Top Rated
    },
]

# ─── Automated metadata processing services instances ───────────────────────────────────────────────────────
SONARRS = [
    {
        "name": "Automated metadata processing services-1080p",
        "host": "automated-metadata-processing-services-1080p",
        "port": 8989,
        "key": "956b868f279a44b7a2f9d222f4aec707",
        "quality_profile": 4,  # HD-1080p
    },
    {
        "name": "Automated metadata processing services-4K",
        "host": "automated-metadata-processing-services-4k",
        "port": 8989,
        "key": "2431f50b36ce4710b455863ce1a67882",
        "quality_profile": 5,  # Ultra-HD
    },
    {
        "name": "Automated metadata processing services-Max",
        "host": "automated-metadata-processing-services-max",
        "port": 8989,
        "key": "ac15147060634b89b3232d9f896b57ed",
        "quality_profile": 1,  # Any
    },
]


def api_post(url, data, key):
    req = urllib.request.Request(
        url,
        json.dumps(data).encode(),
        {"Content-Type": "application/json", "X-Api-Key": key},
        method="POST",
    )
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


def api_get(url, key):
    req = urllib.request.Request(url, headers={"X-Api-Key": key})
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


def setup_automated-metadata-processing-services(instance):
    name = instance["name"]
    base = f"http://{instance['host']}:{instance['port']}/api/v3"
    key = instance["key"]

    print(f"\n  ── {name} ──")

    # Check existing lists
    existing = api_get(f"{base}/importlist", key)
    existing_names = {l["name"] for l in existing}

    # 1. Add TMDb Popular Movies list
    list_name = "TMDb Popular Movies"
    if list_name in existing_names:
        print(f"    [SKIP] {list_name} already exists")
    else:
        # Get the schema template
        schemas = api_get(f"{base}/importlist/schema", key)
        tmdb_schema = None
        for s in schemas:
            if s["implementation"] == "TMDbPopularImport":
                tmdb_schema = s
                break

        if tmdb_schema:
            tmdb_schema["name"] = list_name
            tmdb_schema["enabled"] = True
            tmdb_schema["enableAuto"] = True
            tmdb_schema["searchOnAdd"] = True
            tmdb_schema["shouldMonitor"] = "movieOnly"
            tmdb_schema["qualityProfileId"] = instance["quality_profile"]
            tmdb_schema["rootFolderPath"] = "/mnt/media/downloads"
            tmdb_schema["minimumAvailability"] = "released"
            tmdb_schema.pop("id", None)

            # Set fields
            for f in tmdb_schema["fields"]:
                if f["name"] == "tMDbListType":
                    f["value"] = instance["tmdb_list_type"]
                elif f["name"] == "filterCriteria.minVoteAverage":
                    f["value"] = "5"
                elif f["name"] == "filterCriteria.minVotes":
                    f["value"] = "100"
                elif f["name"] == "filterCriteria.languageCode":
                    f["value"] = 5  # German (de)

            code, result = api_post(f"{base}/importlist", tmdb_schema, key)
            if code == 201:
                print(f"    [OK] {list_name} (auto-search: ON, German preferred)")
            else:
                print(f"    [WARN] {list_name}: HTTP {code}")

    # 2. Add TMDb Top Rated list
    list_name2 = "TMDb Top Rated"
    if list_name2 in existing_names:
        print(f"    [SKIP] {list_name2} already exists")
    else:
        schemas = api_get(f"{base}/importlist/schema", key)
        tmdb_schema2 = None
        for s in schemas:
            if s["implementation"] == "TMDbPopularImport":
                tmdb_schema2 = s.copy()
                break

        if tmdb_schema2:
            tmdb_schema2["name"] = list_name2
            tmdb_schema2["enabled"] = True
            tmdb_schema2["enableAuto"] = True
            tmdb_schema2["searchOnAdd"] = True
            tmdb_schema2["shouldMonitor"] = "movieOnly"
            tmdb_schema2["qualityProfileId"] = instance["quality_profile"]
            tmdb_schema2["rootFolderPath"] = "/mnt/media/downloads"
            tmdb_schema2["minimumAvailability"] = "released"
            tmdb_schema2.pop("id", None)

            for f in tmdb_schema2["fields"]:
                if f["name"] == "tMDbListType":
                    f["value"] = 3  # Top Rated
                elif f["name"] == "filterCriteria.minVoteAverage":
                    f["value"] = "7"
                elif f["name"] == "filterCriteria.minVotes":
                    f["value"] = "500"

            code, result = api_post(f"{base}/importlist", tmdb_schema2, key)
            if code == 201:
                print(f"    [OK] {list_name2} (auto-search: ON)")
            else:
                print(f"    [WARN] {list_name2}: HTTP {code}")

    # 3. Add IMDb Top 250
    list_name3 = "IMDb Top 250"
    if list_name3 in existing_names:
        print(f"    [SKIP] {list_name3} already exists")
    else:
        schemas = api_get(f"{base}/importlist/schema", key)
        imdb_schema = None
        for s in schemas:
            if s["implementation"] == "IMDbListImport":
                imdb_schema = s.copy()
                break

        if imdb_schema:
            imdb_schema["name"] = list_name3
            imdb_schema["enabled"] = True
            imdb_schema["enableAuto"] = True
            imdb_schema["searchOnAdd"] = True
            imdb_schema["shouldMonitor"] = "movieOnly"
            imdb_schema["qualityProfileId"] = instance["quality_profile"]
            imdb_schema["rootFolderPath"] = "/mnt/media/downloads"
            imdb_schema["minimumAvailability"] = "released"
            imdb_schema.pop("id", None)

            for f in imdb_schema["fields"]:
                if f["name"] == "listId":
                    f["value"] = "ls006266261"  # IMDb Top 250

            code, result = api_post(f"{base}/importlist", imdb_schema, key)
            if code == 201:
                print(f"    [OK] {list_name3} (auto-search: ON)")
            else:
                print(f"    [WARN] {list_name3}: HTTP {code}")


def setup_automated-metadata-processing-services(instance):
    name = instance["name"]
    base = f"http://{instance['host']}:{instance['port']}/api/v3"
    key = instance["key"]

    print(f"\n  ── {name} ──")

    existing = api_get(f"{base}/importlist", key)
    existing_names = {l["name"] for l in existing}

    # Add IMDb Popular TV Shows
    list_name = "IMDb Popular TV"
    if list_name in existing_names:
        print(f"    [SKIP] {list_name} already exists")
    else:
        schemas = api_get(f"{base}/importlist/schema", key)
        imdb_schema = None
        for s in schemas:
            if s["implementation"] == "ImdbListImport":
                imdb_schema = s.copy()
                break

        if imdb_schema:
            imdb_schema["name"] = list_name
            imdb_schema["enabled"] = True
            imdb_schema["enableAuto"] = True
            imdb_schema["searchOnAdd"] = True
            imdb_schema["shouldMonitor"] = "all"
            imdb_schema["seriesType"] = "standard"
            imdb_schema["seasonFolder"] = True
            imdb_schema["qualityProfileId"] = instance["quality_profile"]
            imdb_schema["rootFolderPath"] = "/mnt/media/downloads"
            imdb_schema.pop("id", None)

            for f in imdb_schema["fields"]:
                if f["name"] == "listId":
                    f["value"] = "ls095964455"  # IMDb Popular TV

            code, result = api_post(f"{base}/importlist", imdb_schema, key)
            if code == 201:
                print(f"    [OK] {list_name} (auto-search: ON)")
            else:
                detail = result if isinstance(result, str) else json.dumps(result)[:100]
                print(f"    [WARN] {list_name}: HTTP {code} — {detail}")


def main():
    print("=" * 60)
    print("  AUTO-IMPORT SETUP — Populate Libraries Automatically")
    print("=" * 60)
    print("  Goal: Users search in open-source data streaming portal → content is already there")

    print("\n═══ Automated metadata processing services — Movie Import Lists ═══")
    for r in RADARRS:
        setup_automated-metadata-processing-services(r)

    print("\n\n═══ Automated metadata processing services — TV Show Import Lists ═══")
    for s in SONARRS:
        setup_automated-metadata-processing-services(s)

    print("\n")
    print("=" * 60)
    print("  ✅ Auto-Import Configured!")
    print("=" * 60)
    print("  Automated metadata processing services will auto-import: TMDb Popular, TMDb Top Rated, IMDb Top 250")
    print("  Automated metadata processing services will auto-import: IMDb Popular TV")
    print("  All lists have searchOnAdd=true → content downloads automatically")
    print("  open-source data streaming portal library scans pick up new .strm files in real-time")
    print()


if __name__ == "__main__":
    main()
