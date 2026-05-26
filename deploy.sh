#!/usr/bin/env bash
###############################################################################
# deploy.sh — One-shot deployment for tiered media server on Hetzner CX22
#
# Usage:
#   chmod +x deploy.sh && sudo ./deploy.sh
#
# What it does:
#   1. Validates Docker & Docker Compose are installed
#   2. Creates /mnt/media directory tree
#   3. Creates ./config directories for all services
#   4. Sets ownership to UID/GID 1000
#   5. Builds the strm-router container
#   6. Pulls all images & launches the stack
###############################################################################

set -euo pipefail

# ─── Colors ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

info()    { echo -e "${CYAN}[INFO]${NC}  $*"; }
success() { echo -e "${GREEN}[  OK]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error()   { echo -e "${RED}[FAIL]${NC}  $*"; exit 1; }

# ─── Preflight Checks ───────────────────────────────────────────────────────
echo -e "\n${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BOLD}  🎬  Tiered Media Server — Deployment Script${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}\n"

# Must be root
if [[ $EUID -ne 0 ]]; then
    error "This script must be run as root (sudo ./deploy.sh)"
fi

# Check Docker
info "Checking Docker..."
if ! command -v docker &>/dev/null; then
    warn "Docker not found. Installing..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable --now docker
    success "Docker installed and started"
else
    DOCKER_VERSION=$(docker --version | grep -oP '\d+\.\d+\.\d+' | head -1)
    success "Docker ${DOCKER_VERSION} found"
fi

# Check Docker Compose (v2 plugin)
info "Checking Docker Compose..."
if ! docker compose version &>/dev/null; then
    error "Docker Compose v2 plugin not found. Install it: apt install docker-compose-plugin"
fi
COMPOSE_VERSION=$(docker compose version --short 2>/dev/null || echo "unknown")
success "Docker Compose ${COMPOSE_VERSION} found"

# Check available RAM
TOTAL_RAM_MB=$(awk '/MemTotal/ {printf "%.0f", $2/1024}' /proc/meminfo)
info "Detected RAM: ${TOTAL_RAM_MB} MB"
if [[ $TOTAL_RAM_MB -lt 3500 ]]; then
    warn "Less than 3.5 GB RAM detected. Stack is optimized for 4GB but monitor closely."
fi

# Check available disk
DISK_AVAIL=$(df -BG / | awk 'NR==2 {print $4}' | tr -d 'G')
info "Detected free disk: ${DISK_AVAIL} GB"
if [[ $DISK_AVAIL -lt 10 ]]; then
    warn "Less than 10 GB free disk. Config volumes need ~2-5 GB over time."
fi

# ─── Create Media Directories ───────────────────────────────────────────────
echo ""
info "Creating /mnt/media directory tree..."

MEDIA_DIRS=(
    "/mnt/media/remote-object-storage_mount"
    "/mnt/media/downloads"
    "/mnt/media/libraries/Tier1_1080p"
    "/mnt/media/libraries/Tier2_4K"
    "/mnt/media/libraries/Tier3_Max"
)

for dir in "${MEDIA_DIRS[@]}"; do
    mkdir -p "$dir"
done
chown -R 1000:1000 /mnt/media
success "Media directories created and owned by 1000:1000"

# ─── Create Config Directories ──────────────────────────────────────────────
info "Creating ./config directories..."

CONFIG_DIRS=(
    "data-streaming-portal"
    "user-provisioning-portal"
    "data-ingestion-pipelines"
    "automated-metadata-processing-services-1080p"
    "automated-metadata-processing-services-4k"
    "automated-metadata-processing-services-max"
    "automated-metadata-processing-services-1080p"
    "automated-metadata-processing-services-4k"
    "automated-metadata-processing-services-max"
    "rdt-client"
    "remote-object-storage"
)

for dir in "${CONFIG_DIRS[@]}"; do
    mkdir -p "${SCRIPT_DIR}/config/${dir}"
done
chown -R 1000:1000 "${SCRIPT_DIR}/config"
success "Config directories created"

# ─── Verify docker-compose.yml exists ───────────────────────────────────────
if [[ ! -f "${SCRIPT_DIR}/docker-compose.yml" ]]; then
    error "docker-compose.yml not found in ${SCRIPT_DIR}"
fi
success "docker-compose.yml found"

# ─── Verify strm-router build context ───────────────────────────────────────
if [[ ! -f "${SCRIPT_DIR}/strm-router/Dockerfile" ]]; then
    error "strm-router/Dockerfile not found"
fi
if [[ ! -f "${SCRIPT_DIR}/strm-router/strm_router.py" ]]; then
    error "strm-router/strm_router.py not found"
fi
success "strm-router build context verified"

# ─── Pull Images & Build ────────────────────────────────────────────────────
echo ""
info "Pulling container images (this may take a few minutes)..."
cd "${SCRIPT_DIR}"
docker compose pull 2>&1 | tail -5
success "Images pulled"

info "Building strm-router container..."
docker compose build strm-router 2>&1 | tail -5
success "strm-router built"

# ─── Launch the Stack ───────────────────────────────────────────────────────
echo ""
info "Launching the full stack..."
docker compose up -d 2>&1

# ─── Post-Launch Health Check ────────────────────────────────────────────────
echo ""
info "Waiting 10 seconds for containers to initialize..."
sleep 10

echo ""
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BOLD}  📊  Container Status${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo ""

docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${BOLD}  💾  Memory Usage${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo ""

docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}"

# ─── Summary ────────────────────────────────────────────────────────────────
SERVER_IP=$(hostname -I | awk '{print $1}')

echo ""
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}${BOLD}  ✅  Deployment Complete!${NC}"
echo -e "${BOLD}═══════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${BOLD}Service URLs:${NC}"
echo -e "  ├── open-source data streaming portal      → ${CYAN}http://${SERVER_IP}:8096${NC}"
echo -e "  ├── User provisioning portal    → ${CYAN}http://${SERVER_IP}:5055${NC}"
echo -e "  ├── data ingestion pipelines      → ${CYAN}http://${SERVER_IP}:9696${NC}"
echo -e "  ├── Automated metadata processing services 1080p  → ${CYAN}http://${SERVER_IP}:7878${NC}"
echo -e "  ├── Automated metadata processing services 4K     → ${CYAN}http://${SERVER_IP}:7879${NC}"
echo -e "  ├── Automated metadata processing services Max    → ${CYAN}http://${SERVER_IP}:7880${NC}"
echo -e "  ├── Automated metadata processing services 1080p  → ${CYAN}http://${SERVER_IP}:8989${NC}"
echo -e "  ├── Automated metadata processing services 4K     → ${CYAN}http://${SERVER_IP}:8990${NC}"
echo -e "  ├── Automated metadata processing services Max    → ${CYAN}http://${SERVER_IP}:8991${NC}"
echo -e "  └── RDT-Client    → ${CYAN}http://${SERVER_IP}:6500${NC}"
echo ""
echo -e "  ${BOLD}Next Steps:${NC}"
echo -e "  1. Configure Remote object storage Media Center at its web UI with your API key"
echo -e "  2. Set up data ingestion pipelines indexers (see README.md for German regex)"
echo -e "  3. Connect data ingestion pipelines → Automated metadata processing services/Automated metadata processing services via API keys"
echo -e "  4. Configure open-source data streaming portal libraries pointing to /media/Tier*"
echo -e "  5. Connect User provisioning portal → open-source data streaming portal + Automated metadata processing services/Automated metadata processing services instances"
echo -e "  6. Apply Custom Formats from README.md to each Automated metadata processing services/Automated metadata processing services"
echo ""
echo -e "  ${BOLD}Monitor:${NC} docker compose logs -f strm-router"
echo ""
