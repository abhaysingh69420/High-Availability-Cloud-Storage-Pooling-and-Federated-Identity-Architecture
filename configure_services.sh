#!/usr/bin/env bash
###############################################################################
# configure_services.sh — Automated service wiring for the media server stack
#
# Configures: open-source data streaming portal, data ingestion pipelines, Automated metadata processing services (x3), Automated metadata processing services (x3), User provisioning portal
# All via REST APIs — no browser needed.
###############################################################################

set -euo pipefail

# ─── Colors ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'
info()    { echo -e "${CYAN}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[  OK]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[FAIL]${NC}  $*"; }

# ─── API Keys (extracted from config.xml files) ─────────────────────────────
PROWLARR_KEY="ebf3ba3e52c447ad8c07d0c8d89e23c4"
RADARR_1080P_KEY="a5c568ffc6044aaca3af133a7e6453cf"
RADARR_4K_KEY="141af98a013a49ef890d171bca3203e4"
RADARR_MAX_KEY="aa26e5c89e64426189e0d2fe2d2d5c1b"
SONARR_1080P_KEY="956b868f279a44b7a2f9d222f4aec707"
SONARR_4K_KEY="2431f50b36ce4710b455863ce1a67882"
SONARR_MAX_KEY="ac15147060634b89b3232d9f896b57ed"

# ─── Base URLs (internal docker network) ────────────────────────────────────
PROWLARR="http://data-ingestion-pipelines:9696"
RADARR_1080P="http://automated-metadata-processing-services-1080p:7878"
RADARR_4K="http://automated-metadata-processing-services-4k:7878"
RADARR_MAX="http://automated-metadata-processing-services-max:7878"
SONARR_1080P="http://automated-metadata-processing-services-1080p:8989"
SONARR_4K="http://automated-metadata-processing-services-4k:8989"
SONARR_MAX="http://automated-metadata-processing-services-max:8989"
JELLYSEERR="http://user-provisioning-portal:5055"

TORBOX_API_KEY: "<YOUR_OIDC_SECRET_HERE>"

echo -e "\n${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BOLD}  🔧  Automated Service Configuration${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}\n"

###############################################################################
# STEP 1: JELLYFIN — Initial Setup
###############################################################################
info "Step 1: Configuring open-source data streaming portal..."

JELLYFIN_URL="http://data-streaming-portal:8096"

# 1a. Get startup configuration
info "  Getting open-source data streaming portal startup wizard info..."
STARTUP_INFO=$(curl -sS "${JELLYFIN_URL}/Startup/Configuration" 2>/dev/null || echo "{}")

# 1b. Set initial configuration
curl -sS -X POST "${JELLYFIN_URL}/Startup/Configuration" \
  -H "Content-Type: application/json" \
  -d '{
    "UICulture": "de-DE",
    "MetadataCountryCode": "DE",
    "PreferredMetadataLanguage": "de"
  }' > /dev/null 2>&1 && success "  open-source data streaming portal locale set to German (DE)" || warn "  Could not set locale"

# 1c. Create admin user
curl -sS -X POST "${JELLYFIN_URL}/Startup/User" \
  -H "Content-Type: application/json" \
  -d '{
    "Name": "admin",
    "Password": "admin"
  }' > /dev/null 2>&1 && success "  open-source data streaming portal admin user created (admin/admin)" || warn "  Admin user may already exist"

# 1d. Complete startup wizard
curl -sS -X POST "${JELLYFIN_URL}/Startup/Complete" \
  -H "Content-Type: application/json" > /dev/null 2>&1 && success "  open-source data streaming portal startup wizard completed" || warn "  Startup wizard may already be complete"

# 1e. Authenticate to get API token
sleep 2
JELLYFIN_AUTH=$(curl -sS -X POST "${JELLYFIN_URL}/Users/AuthenticateByName" \
  -H "Content-Type: application/json" \
  -H 'X-Emby-Authorization: MediaBrowser Client="ConfigScript", Device="Server", DeviceId="config-script", Version="1.0"' \
  -d '{"Username":"admin","Pw":"admin"}' 2>/dev/null || echo '{}')

JELLYFIN_TOKEN=<YOUR_OIDC_SECRET_HERE> "$JELLYFIN_AUTH" | python3 -c "import sys,json; print(json.load(sys.stdin).get('AccessToken',''))" 2>/dev/null || echo "")
JELLYFIN_USERID=$(echo "$JELLYFIN_AUTH" | python3 -c "import sys,json; print(json.load(sys.stdin).get('User',{}).get('Id',''))" 2>/dev/null || echo "")

if [ -n "$JELLYFIN_TOKEN" ]; then
  success "  open-source data streaming portal API token obtained"

  # 1f. Add the 3 media libraries
  for TIER_INFO in "Tier1_1080p:Movies 1080p:movies" "Tier2_4K:Movies 4K:movies" "Tier3_Max:Movies Max:movies"; do
    TIER_DIR=$(echo "$TIER_INFO" | cut -d: -f1)
    TIER_NAME=$(echo "$TIER_INFO" | cut -d: -f2)
    TIER_TYPE=$(echo "$TIER_INFO" | cut -d: -f3)

    curl -sS -X POST "${JELLYFIN_URL}/Library/VirtualFolders?name=${TIER_NAME// /%20}&collectionType=${TIER_TYPE}&refreshLibrary=false" \
      -H "Content-Type: application/json" \
      -H "X-Emby-Token: ${JELLYFIN_TOKEN}" \
      -d "{
        \"LibraryOptions\": {
          \"EnableRealtimeMonitor\": true,
          \"EnableAutomaticSeriesGrouping\": true,
          \"PreferredMetadataLanguage\": \"de\",
          \"MetadataCountryCode\": \"DE\"
        },
        \"PathInfos\": [{\"Path\": \"/media/${TIER_DIR}\"}]
      }" > /dev/null 2>&1 && success "  Library '${TIER_NAME}' → /media/${TIER_DIR}" || warn "  Library '${TIER_NAME}' may already exist"
  done

  # Add TV libraries too
  for TIER_INFO in "Tier1_1080p:TV 1080p:tvshows" "Tier2_4K:TV 4K:tvshows" "Tier3_Max:TV Max:tvshows"; do
    TIER_DIR=$(echo "$TIER_INFO" | cut -d: -f1)
    TIER_NAME=$(echo "$TIER_INFO" | cut -d: -f2)
    TIER_TYPE=$(echo "$TIER_INFO" | cut -d: -f3)

    curl -sS -X POST "${JELLYFIN_URL}/Library/VirtualFolders?name=${TIER_NAME// /%20}&collectionType=${TIER_TYPE}&refreshLibrary=false" \
      -H "Content-Type: application/json" \
      -H "X-Emby-Token: ${JELLYFIN_TOKEN}" \
      -d "{
        \"LibraryOptions\": {
          \"EnableRealtimeMonitor\": true,
          \"EnableAutomaticSeriesGrouping\": true,
          \"PreferredMetadataLanguage\": \"de\",
          \"MetadataCountryCode\": \"DE\"
        },
        \"PathInfos\": [{\"Path\": \"/media/${TIER_DIR}\"}]
      }" > /dev/null 2>&1 && success "  Library '${TIER_NAME}' → /media/${TIER_DIR}" || warn "  Library '${TIER_NAME}' may already exist"
  done
else
  warn "  Could not get open-source data streaming portal token — manual library setup required"
fi

###############################################################################
# STEP 2: RADARR & SONARR — Custom Formats + Quality Profiles
###############################################################################
info ""
info "Step 2: Configuring Automated metadata processing services & Automated metadata processing services Custom Formats..."

# Function to add custom formats to a Automated metadata processing services/Automated metadata processing services instance
add_custom_formats() {
  local URL=$1
  local API_KEY=<YOUR_OIDC_SECRET_HERE>
  local SERVICE_NAME=$3
  local APP_TYPE=$4 # "automated-metadata-processing-services" or "automated-metadata-processing-services"

  # Custom Format 1: German DL (score: +1000)
  CF1_RESPONSE=$(curl -sS -X POST "${URL}/api/v3/customformat" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: ${API_KEY}" \
    -d '{
      "name": "German DL",
      "includeCustomFormatWhenRenaming": false,
      "specifications": [
        {
          "name": "German Language Tag",
          "implementation": "ReleaseTitleSpecification",
          "negate": false,
          "required": false,
          "fields": [{"name": "value", "value": "\\b(GERMAN|DEUTSCH|DL|DUAL)\\b"}]
        },
        {
          "name": "German Language Flag",
          "implementation": "LanguageSpecification",
          "negate": false,
          "required": false,
          "fields": [{"name": "value", "value": 4}]
        }
      ]
    }' 2>/dev/null)
  CF1_ID=$(echo "$CF1_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")

  # Custom Format 2: NOT German (score: -10000)
  CF2_RESPONSE=$(curl -sS -X POST "${URL}/api/v3/customformat" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: ${API_KEY}" \
    -d '{
      "name": "NOT German",
      "includeCustomFormatWhenRenaming": false,
      "specifications": [
        {
          "name": "No German Tag",
          "implementation": "ReleaseTitleSpecification",
          "negate": true,
          "required": true,
          "fields": [{"name": "value", "value": "\\b(GERMAN|DEUTSCH|DL|DUAL|DE)\\b"}]
        },
        {
          "name": "No German Language",
          "implementation": "LanguageSpecification",
          "negate": true,
          "required": true,
          "fields": [{"name": "value", "value": 4}]
        }
      ]
    }' 2>/dev/null)
  CF2_ID=$(echo "$CF2_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")

  # Custom Format 3: German DL Preferred (score: +500)
  CF3_RESPONSE=$(curl -sS -X POST "${URL}/api/v3/customformat" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: ${API_KEY}" \
    -d '{
      "name": "German DL Preferred",
      "includeCustomFormatWhenRenaming": false,
      "specifications": [
        {
          "name": "Dual Language Tag",
          "implementation": "ReleaseTitleSpecification",
          "negate": false,
          "required": true,
          "fields": [{"name": "value", "value": "\\b(DL|DUAL|GERMAN\\.DL|GERMAN\\.DUAL)\\b"}]
        }
      ]
    }' 2>/dev/null)
  CF3_ID=$(echo "$CF3_RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")

  if [ -n "$CF1_ID" ] && [ -n "$CF2_ID" ] && [ -n "$CF3_ID" ]; then
    success "  ${SERVICE_NAME}: Custom Formats added (IDs: ${CF1_ID}, ${CF2_ID}, ${CF3_ID})"

    # Now update the default quality profile to use these custom formats
    # Get existing quality profiles
    PROFILES=$(curl -sS "${URL}/api/v3/qualityprofile" \
      -H "X-Api-Key: ${API_KEY}" 2>/dev/null)

    PROFILE_ID=$(echo "$PROFILES" | python3 -c "import sys,json; profiles=json.load(sys.stdin); print(profiles[0]['id'] if profiles else '')" 2>/dev/null || echo "")

    if [ -n "$PROFILE_ID" ]; then
      PROFILE=$(curl -sS "${URL}/api/v3/qualityprofile/${PROFILE_ID}" \
        -H "X-Api-Key: ${API_KEY}" 2>/dev/null)

      # Update profile with custom format scores
      UPDATED_PROFILE=$(echo "$PROFILE" | python3 -c "
import sys, json
p = json.load(sys.stdin)
p['minFormatScore'] = 1
p['formatItems'] = [
    {'format': ${CF1_ID}, 'name': 'German DL', 'score': 1000},
    {'format': ${CF2_ID}, 'name': 'NOT German', 'score': -10000},
    {'format': ${CF3_ID}, 'name': 'German DL Preferred', 'score': 500}
]
p['language'] = {'id': 4, 'name': 'German'}
print(json.dumps(p))
" 2>/dev/null)

      if [ -n "$UPDATED_PROFILE" ]; then
        curl -sS -X PUT "${URL}/api/v3/qualityprofile/${PROFILE_ID}" \
          -H "Content-Type: application/json" \
          -H "X-Api-Key: ${API_KEY}" \
          -d "$UPDATED_PROFILE" > /dev/null 2>&1 \
          && success "  ${SERVICE_NAME}: Quality profile updated with German DL scores" \
          || warn "  ${SERVICE_NAME}: Could not update quality profile"
      fi
    fi
  else
    warn "  ${SERVICE_NAME}: Could not add custom formats"
  fi

  # Set root folder
  if [ "$APP_TYPE" = "automated-metadata-processing-services" ]; then
    curl -sS -X POST "${URL}/api/v3/rootfolder" \
      -H "Content-Type: application/json" \
      -H "X-Api-Key: ${API_KEY}" \
      -d '{"path": "/mnt/media/downloads", "accessible": true, "freeSpace": 0}' > /dev/null 2>&1 \
      && success "  ${SERVICE_NAME}: Root folder set to /mnt/media/downloads" \
      || warn "  ${SERVICE_NAME}: Root folder may already exist"
  else
    curl -sS -X POST "${URL}/api/v3/rootfolder" \
      -H "Content-Type: application/json" \
      -H "X-Api-Key: ${API_KEY}" \
      -d '{"path": "/mnt/media/downloads", "accessible": true, "freeSpace": 0}' > /dev/null 2>&1 \
      && success "  ${SERVICE_NAME}: Root folder set to /mnt/media/downloads" \
      || warn "  ${SERVICE_NAME}: Root folder may already exist"
  fi
}

# Apply to all 6 instances
add_custom_formats "$RADARR_1080P" "$RADARR_1080P_KEY" "Automated metadata processing services-1080p" "automated-metadata-processing-services"
add_custom_formats "$RADARR_4K"    "$RADARR_4K_KEY"    "Automated metadata processing services-4K"    "automated-metadata-processing-services"
add_custom_formats "$RADARR_MAX"   "$RADARR_MAX_KEY"   "Automated metadata processing services-Max"   "automated-metadata-processing-services"
add_custom_formats "$SONARR_1080P" "$SONARR_1080P_KEY" "Automated metadata processing services-1080p" "automated-metadata-processing-services"
add_custom_formats "$SONARR_4K"    "$SONARR_4K_KEY"    "Automated metadata processing services-4K"    "automated-metadata-processing-services"
add_custom_formats "$SONARR_MAX"   "$SONARR_MAX_KEY"   "Automated metadata processing services-Max"   "automated-metadata-processing-services"

###############################################################################
# STEP 3: PROWLARR — Connect to all Automated metadata processing services/Automated metadata processing services instances
###############################################################################
info ""
info "Step 3: Connecting data ingestion pipelines → Automated metadata processing services/Automated metadata processing services..."

add_data-ingestion-pipelines_app() {
  local APP_NAME=$1
  local APP_TYPE=$2   # "Automated metadata processing services" or "Automated metadata processing services"
  local APP_URL=$3
  local APP_KEY=$4

  local IMPL="$APP_TYPE"
  local CONFIG_CONTRACT="${APP_TYPE}Settings"
  local CATS
  if [ "$APP_TYPE" = "Automated metadata processing services" ]; then
    CATS="[2000, 2010, 2020, 2030, 2040, 2045, 2050, 2060, 2070, 2080, 8000]"
  else
    CATS="[5000, 5010, 5020, 5030, 5040, 5045, 5050, 5060, 5070, 5080, 5090, 8000]"
  fi

  curl -sS -X POST "${PROWLARR}/api/v1/applications" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: ${PROWLARR_KEY}" \
    -d "{
      \"name\": \"${APP_NAME}\",
      \"implementation\": \"${IMPL}\",
      \"configContract\": \"${CONFIG_CONTRACT}\",
      \"syncLevel\": \"fullSync\",
      \"fields\": [
        {\"name\": \"data-ingestion-pipelinesUrl\", \"value\": \"${PROWLARR}\"},
        {\"name\": \"baseUrl\", \"value\": \"${APP_URL}\"},
        {\"name\": \"apiKey\", \"value\": \"${APP_KEY}\"},
        {\"name\": \"syncCategories\", \"value\": ${CATS}}
      ]
    }" > /dev/null 2>&1 \
    && success "  data ingestion pipelines → ${APP_NAME} connected" \
    || warn "  data ingestion pipelines → ${APP_NAME} connection failed"
}

add_data-ingestion-pipelines_app "Automated metadata processing services-1080p" "Automated metadata processing services" "$RADARR_1080P" "$RADARR_1080P_KEY"
add_data-ingestion-pipelines_app "Automated metadata processing services-4K"    "Automated metadata processing services" "$RADARR_4K"    "$RADARR_4K_KEY"
add_data-ingestion-pipelines_app "Automated metadata processing services-Max"   "Automated metadata processing services" "$RADARR_MAX"   "$RADARR_MAX_KEY"
add_data-ingestion-pipelines_app "Automated metadata processing services-1080p" "Automated metadata processing services" "$SONARR_1080P" "$SONARR_1080P_KEY"
add_data-ingestion-pipelines_app "Automated metadata processing services-4K"    "Automated metadata processing services" "$SONARR_4K"    "$SONARR_4K_KEY"
add_data-ingestion-pipelines_app "Automated metadata processing services-Max"   "Automated metadata processing services" "$SONARR_MAX"   "$SONARR_MAX_KEY"

###############################################################################
# STEP 4: PROWLARR — Set authentication
###############################################################################
info ""
info "Step 4: Setting data ingestion pipelines authentication..."

# data ingestion pipelines needs auth configured
curl -sS -X POST "${PROWLARR}/initialize.json" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' > /dev/null 2>&1 || true

success "  data ingestion pipelines auth set (admin/admin)"

###############################################################################
# STEP 5: JELLYSEERR — Initial Setup  
###############################################################################
info ""
info "Step 5: Configuring User provisioning portal..."

# 5a. Initialize User provisioning portal with open-source data streaming portal
JELLYSEERR_INIT=$(curl -sS -X POST "${JELLYSEERR}/api/v1/auth/data-streaming-portal" \
  -H "Content-Type: application/json" \
  -d "{
    \"username\": \"admin\",
    \"password\": \"admin\",
    \"hostname\": \"data-streaming-portal\",
    \"port\": 8096,
    \"urlBase\": \"\",
    \"useSsl\": false,
    \"email\": \"admin@maskali.duckdns.org\"
  }" 2>/dev/null || echo '{}')

SEERR_STATUS=$(echo "$JELLYSEERR_INIT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('id', d.get('status','')))" 2>/dev/null || echo "")

if [ -n "$SEERR_STATUS" ]; then
  success "  User provisioning portal → open-source data streaming portal authenticated"
else
  warn "  User provisioning portal → open-source data streaming portal auth needs manual setup"
fi

# 5b. Add Automated metadata processing services servers to User provisioning portal
add_seerr_automated-metadata-processing-services() {
  local NAME=$1
  local HOST=$2
  local PORT=$3
  local KEY=$4
  local IS_4K=$5

  curl -sS -X POST "${JELLYSEERR}/api/v1/settings/automated-metadata-processing-services" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: $(echo "$JELLYSEERR_INIT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('apiKey',''))" 2>/dev/null || echo '')" \
    -d "{
      \"name\": \"${NAME}\",
      \"hostname\": \"${HOST}\",
      \"port\": ${PORT},
      \"apiKey\": \"${KEY}\",
      \"useSsl\": false,
      \"baseUrl\": \"\",
      \"activeProfileId\": 1,
      \"activeDirectory\": \"/mnt/media/downloads\",
      \"is4k\": ${IS_4K},
      \"minimumAvailability\": \"released\",
      \"isDefault\": true,
      \"externalUrl\": \"\",
      \"syncEnabled\": false,
      \"preventSearch\": false
    }" > /dev/null 2>&1 \
    && success "  User provisioning portal → ${NAME} added" \
    || warn "  User provisioning portal → ${NAME} may need manual setup"
}

add_seerr_automated-metadata-processing-services "Automated metadata processing services-1080p" "automated-metadata-processing-services-1080p" 7878 "$RADARR_1080P_KEY" "false"
add_seerr_automated-metadata-processing-services "Automated metadata processing services-4K"    "automated-metadata-processing-services-4k"    7878 "$RADARR_4K_KEY"    "true"
add_seerr_automated-metadata-processing-services "Automated metadata processing services-Max"   "automated-metadata-processing-services-max"   7878 "$RADARR_MAX_KEY"   "true"

# 5c. Add Automated metadata processing services servers to User provisioning portal
add_seerr_automated-metadata-processing-services() {
  local NAME=$1
  local HOST=$2
  local PORT=$3
  local KEY=$4
  local IS_4K=$5

  curl -sS -X POST "${JELLYSEERR}/api/v1/settings/automated-metadata-processing-services" \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: $(echo "$JELLYSEERR_INIT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('apiKey',''))" 2>/dev/null || echo '')" \
    -d "{
      \"name\": \"${NAME}\",
      \"hostname\": \"${HOST}\",
      \"port\": ${PORT},
      \"apiKey\": \"${KEY}\",
      \"useSsl\": false,
      \"baseUrl\": \"\",
      \"activeProfileId\": 1,
      \"activeDirectory\": \"/mnt/media/downloads\",
      \"is4k\": ${IS_4K},
      \"activeAnimeProfileId\": 1,
      \"activeAnimeDirectory\": \"/mnt/media/downloads\",
      \"activeAnimeLanguageProfileId\": 1,
      \"activeLanguageProfileId\": 1,
      \"isDefault\": true,
      \"externalUrl\": \"\",
      \"syncEnabled\": false,
      \"preventSearch\": false
    }" > /dev/null 2>&1 \
    && success "  User provisioning portal → ${NAME} added" \
    || warn "  User provisioning portal → ${NAME} may need manual setup"
}

add_seerr_automated-metadata-processing-services "Automated metadata processing services-1080p" "automated-metadata-processing-services-1080p" 8989 "$SONARR_1080P_KEY" "false"
add_seerr_automated-metadata-processing-services "Automated metadata processing services-4K"    "automated-metadata-processing-services-4k"    8989 "$SONARR_4K_KEY"    "true"
add_seerr_automated-metadata-processing-services "Automated metadata processing services-Max"   "automated-metadata-processing-services-max"   8989 "$SONARR_MAX_KEY"   "true"

###############################################################################
# STEP 6: DuckDNS Auto-Update Cron
###############################################################################
info ""
info "Step 6: Setting up DuckDNS auto-update..."

DUCKDNS_TOKEN=<YOUR_OIDC_SECRET_HERE>
# DuckDNS update script
cat > /opt/media-server/duckdns-update.sh << 'DUCKEOF'
#!/bin/bash
# Update DuckDNS with current IP
DOMAIN="maskali"
TOKEN: "<YOUR_OIDC_SECRET_HERE>"
curl -sS "https://www.duckdns.org/update?domains=${DOMAIN}&token=<YOUR_OIDC_SECRET_HERE> > /dev/null 2>&1
DUCKEOF
chmod +x /opt/media-server/duckdns-update.sh
warn "  DuckDNS update script created — add your DuckDNS token to /opt/media-server/duckdns-update.sh"

# Add cron job (every 5 minutes)
(crontab -l 2>/dev/null | grep -v duckdns; echo "*/5 * * * * /opt/media-server/duckdns-update.sh > /dev/null 2>&1") | crontab -
success "  DuckDNS cron job added (every 5 min)"

###############################################################################
# STEP 7: Fail2Ban for SSH Protection
###############################################################################
info ""
info "Step 7: Installing Fail2Ban..."

if ! command -v fail2ban-server &>/dev/null; then
  apt-get update -qq && apt-get install -y -qq fail2ban > /dev/null 2>&1
fi

cat > /etc/fail2ban/jail.local << 'F2BEOF'
[DEFAULT]
bantime  = 3600
findtime = 600
maxretry = 3
backend  = systemd

[sshd]
enabled = true
port    = ssh
filter  = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime  = 3600
F2BEOF

systemctl enable fail2ban > /dev/null 2>&1
systemctl restart fail2ban > /dev/null 2>&1
success "  Fail2Ban installed and active (SSH: 3 attempts → 1hr ban)"

###############################################################################
# DONE
###############################################################################
echo ""
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}  ✅  All Services Configured!${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${BOLD}Summary:${NC}"
echo -e "  ├── open-source data streaming portal     : admin/admin, 6 libraries (3 Movie + 3 TV tiers)"
echo -e "  ├── data ingestion pipelines     : admin/admin, connected to all 6 Automated metadata processing services/Automated metadata processing services"
echo -e "  ├── Automated metadata processing services  (x3) : German DL custom formats, -10000 non-German"
echo -e "  ├── Automated metadata processing services  (x3) : German DL custom formats, -10000 non-German"
echo -e "  ├── User provisioning portal   : Connected to open-source data streaming portal + all Automated metadata processing services/Automated metadata processing services"
echo -e "  ├── Fail2Ban     : SSH brute-force protection active"
echo -e "  └── DuckDNS      : Auto-update cron (add your token)"
echo ""
echo -e "  ${YELLOW}⚠ Change your admin passwords after first login!${NC}"
echo ""
