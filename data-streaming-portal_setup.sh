#!/bin/bash
set -e

BASE="http://localhost:8096"

echo "=== Authenticating ==="
AUTH=$(curl -sS -X POST "$BASE/Users/AuthenticateByName" \
  -H "Content-Type: application/json" \
  -H 'X-Emby-Authorization: MediaBrowser Client="Setup", Device="Server", DeviceId="setup", Version="1.0"' \
  -d '{"Username":"admin","Pw":"admin"}')

TOKEN=<YOUR_OIDC_SECRET_HERE> "$AUTH" | grep -o '"AccessToken":"[^"]*"' | head -1 | cut -d'"' -f4)
echo "Token: $TOKEN"

if [ -z "$TOKEN" ]; then
  echo "FAILED to get token"
  echo "Response: $AUTH"
  exit 1
fi

echo "=== Adding libraries ==="

add_lib() {
  local NAME_ENC="$1"
  local DIR="$2"
  local TYPE="$3"

  local CODE=$(curl -sS -o /dev/null -w "%{http_code}" -X POST \
    "${BASE}/Library/VirtualFolders?name=${NAME_ENC}&collectionType=${TYPE}&refreshLibrary=false" \
    -H "Content-Type: application/json" \
    -H "X-Emby-Token: ${TOKEN}" \
    -d "{\"LibraryOptions\":{\"EnableRealtimeMonitor\":true,\"PreferredMetadataLanguage\":\"de\",\"MetadataCountryCode\":\"DE\"},\"PathInfos\":[{\"Path\":\"/media/${DIR}\"}]}")

  local DISPLAY=$(echo "$NAME_ENC" | sed 's/%20/ /g')
  echo "  ${DISPLAY} -> /media/${DIR} [HTTP ${CODE}]"
}

add_lib "Movies%201080p" "Tier1_1080p" "movies"
add_lib "Movies%204K"    "Tier2_4K"    "movies"
add_lib "Movies%20Max"   "Tier3_Max"   "movies"
add_lib "TV%201080p"     "Tier1_1080p" "tvshows"
add_lib "TV%204K"        "Tier2_4K"    "tvshows"
add_lib "TV%20Max"       "Tier3_Max"   "tvshows"

echo ""
echo "=== ALL DONE ==="
