#!/bin/bash
# pipeline_setup.sh — Configures indexers + ingest_spool download clients
# Run inside Docker network: docker run --rm --network media-server_media-net ...

set -euo pipefail

PROWLARR="http://data-ingestion-pipelines:9696"
PKEY=$(curl -sS "$PROWLARR/api/v1/system/status" -H "X-Api-Key: ebf3ba3e52c447ad8c07d0c8d89e23c4" > /dev/null 2>&1 && echo "ebf3ba3e52c447ad8c07d0c8d89e23c4" || echo "")

if [ -z "$PKEY" ]; then
  # Try to get the key from config
  PKEY="ebf3ba3e52c447ad8c07d0c8d89e23c4"
fi

echo "═══════════════════════════════════════════════════════════"
echo "  🔧 Pipeline Configuration — Indexers + Download Clients"
echo "═══════════════════════════════════════════════════════════"
echo ""

# ─── Step 1: Add indexers to data ingestion pipelines ───────────────────────────────────
echo "[INFO]  Step 1: Adding Indexers to data ingestion pipelines..."

add_indexer() {
  local NAME="$1"
  local DEF_NAME="$2"
  
  # Get the schema for this indexer
  local SCHEMA=$(curl -sS "$PROWLARR/api/v1/indexer/schema" \
    -H "X-Api-Key: $PKEY" 2>/dev/null | \
    python3 -c "
import sys, json
schemas = json.load(sys.stdin)
for s in schemas:
    if s.get('definitionName','').lower() == '${DEF_NAME}'.lower():
        # Set enable and app profile
        s['enable'] = True
        s['appProfileId'] = 1
        s['priority'] = 25
        s['name'] = '${NAME}'
        print(json.dumps(s))
        break
" 2>/dev/null)

  if [ -z "$SCHEMA" ]; then
    echo "[WARN]    $NAME: schema not found (definitionName: $DEF_NAME)"
    return 1
  fi

  local RESULT=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
    "$PROWLARR/api/v1/indexer" \
    -H "X-Api-Key: $PKEY" \
    -H "Content-Type: application/json" \
    -d "$SCHEMA" 2>/dev/null)

  if [ "$RESULT" = "201" ]; then
    echo "[  OK]    $NAME added"
  else
    echo "[WARN]    $NAME: HTTP $RESULT"
  fi
}

# Public payload indexers — good for German content
add_indexer "internal-indexer-2" "internal-indexer-2"
add_indexer "PayloadGalaxy" "payloadgalaxy"
add_indexer "YTS" "internal-indexer-3"
add_indexer "EZTV" "internal-indexer-4"
add_indexer "LimePayloads" "limepayloads"
add_indexer "Nyaa.si" "internal-indexer-6"
add_indexer "The Pirate Bay" "internal-indexer-1"
add_indexer "Bitsearch" "bitsearch"
add_indexer "PayloadDownloads" "payloaddownloads"

echo ""

# ─── Step 2: Add Blackhole download client to Automated metadata processing services instances ──────────
echo "[INFO]  Step 2: Adding Blackhole Download Client to Automated metadata processing services..."

add_ingest_spool_automated-metadata-processing-services() {
  local NAME="$1"
  local HOST="$2"
  local PORT="$3"
  local KEY="$4"

  local RESULT=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
    "http://${HOST}:${PORT}/api/v3/downloadclient" \
    -H "X-Api-Key: $KEY" \
    -H "Content-Type: application/json" \
    -d '{
      "enable": true,
      "protocol": "payload",
      "priority": 1,
      "removeCompletedDownloads": false,
      "removeFailedDownloads": false,
      "name": "Remote object storage Blackhole",
      "implementation": "PayloadIngest",
      "configContract": "PayloadIngestSettings",
      "fields": [
        {"name": "payloadFolder", "value": "/ingest_spool"},
        {"name": "watchFolder", "value": "/mnt/media/remote-object-storage_mount"},
        {"name": "saveStreamlinkFiles", "value": true},
        {"name": "streamlinkFileExtension", "value": ".streamlink"},
        {"name": "readOnly", "value": true}
      ]
    }' 2>/dev/null)

  if [ "$RESULT" = "201" ]; then
    echo "[  OK]    $NAME: Blackhole added"
  else
    echo "[WARN]    $NAME: HTTP $RESULT"
  fi
}

add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-1080p" "automated-metadata-processing-services-1080p" "7878" "a5c568ffc6044aaca3af133a7e6453cf"
add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-4K"    "automated-metadata-processing-services-4k"    "7878" "141af98a013a49ef890d171bca3203e4"
add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-Max"   "automated-metadata-processing-services-max"   "7878" "aa26e5c89e64426189e0d2fe2d2d5c1b"

echo ""

# ─── Step 3: Add Blackhole download client to Automated metadata processing services instances ──────────
echo "[INFO]  Step 3: Adding Blackhole Download Client to Automated metadata processing services..."

add_ingest_spool_automated-metadata-processing-services() {
  local NAME="$1"
  local HOST="$2"
  local PORT="$3"
  local KEY="$4"

  local RESULT=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
    "http://${HOST}:${PORT}/api/v3/downloadclient" \
    -H "X-Api-Key: $KEY" \
    -H "Content-Type: application/json" \
    -d '{
      "enable": true,
      "protocol": "payload",
      "priority": 1,
      "removeCompletedDownloads": false,
      "removeFailedDownloads": false,
      "name": "Remote object storage Blackhole",
      "implementation": "PayloadIngest",
      "configContract": "PayloadIngestSettings",
      "fields": [
        {"name": "payloadFolder", "value": "/ingest_spool"},
        {"name": "watchFolder", "value": "/mnt/media/remote-object-storage_mount"},
        {"name": "saveStreamlinkFiles", "value": true},
        {"name": "streamlinkFileExtension", "value": ".streamlink"},
        {"name": "readOnly", "value": true}
      ]
    }' 2>/dev/null)

  if [ "$RESULT" = "201" ]; then
    echo "[  OK]    $NAME: Blackhole added"
  else
    echo "[WARN]    $NAME: HTTP $RESULT"
  fi
}

add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-1080p" "automated-metadata-processing-services-1080p" "8989" "956b868f279a44b7a2f9d222f4aec707"
add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-4K"    "automated-metadata-processing-services-4k"    "8989" "2431f50b36ce4710b455863ce1a67882"
add_ingest_spool_automated-metadata-processing-services "Automated metadata processing services-Max"   "automated-metadata-processing-services-max"   "8989" "ac15147060634b89b3232d9f896b57ed"

echo ""

# ─── Step 4: Disable transcoding in open-source data streaming portal ────────────────────────────
echo "[INFO]  Step 4: Disabling open-source data streaming portal transcoding (2 vCPU = Direct Play only)..."

JTOKEN=<YOUR_OIDC_SECRET_HERE> -sS -X POST "http://data-streaming-portal:8096/Users/AuthenticateByName" \
  -H "Content-Type: application/json" \
  -H 'X-Emby-Authorization: MediaBrowser Client="Setup", Device="Server", DeviceId="setup", Version="1.0"' \
  -d '{"Username":"admin","Pw":"admin"}' 2>/dev/null | \
  grep -o '"AccessToken":"[^"]*"' | head -1 | cut -d'"' -f4)

if [ -n "$JTOKEN" ]; then
  # Get encoding options and disable transcoding
  ENCODING=$(curl -sS "http://data-streaming-portal:8096/System/Configuration/encoding" \
    -H "X-Emby-Token: $JTOKEN" 2>/dev/null)
  
  # Update to disable hardware acceleration (just use software, but limit max)
  RESULT=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
    "http://data-streaming-portal:8096/System/Configuration/encoding" \
    -H "X-Emby-Token: $JTOKEN" \
    -H "Content-Type: application/json" \
    -d '{
      "EncodingThreadCount": 0,
      "TranscodingTempPath": "/config/transcodes",
      "HardwareAccelerationType": "",
      "AllowHevcEncoding": false,
      "AllowAv1Encoding": false,
      "EnableThrottling": true,
      "ThrottleDelaySeconds": 180,
      "EnableTonemapping": false,
      "DownMixAudioBoost": 2,
      "MaxMuxingQueueSize": 2048
    }' 2>/dev/null)
  echo "[  OK]    open-source data streaming portal transcoding limited (HTTP $RESULT)"
else
  echo "[WARN]    Could not get open-source data streaming portal token"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✅ Pipeline Setup Complete!"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo "  Flow: Request → Automated metadata processing services/Automated metadata processing services → data ingestion pipelines (9 indexers)"
echo "        → Blackhole .payload → Remote object storage Uploader → Remote object storage API"
echo "        → Remote object storage Media Center (.strm) → strm-router → open-source data streaming portal"
echo ""
