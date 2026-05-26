# 🎬 Tiered Media Server Infrastructure

> **Target:** Hetzner CX22 (2 vCPU · 4GB RAM · 40GB NVMe)
> **Stack:** open-source data streaming portal + User provisioning portal + data ingestion pipelines + 3× Automated metadata processing services + 3× Automated metadata processing services + RDT-Client + Remote object storage + strm-router

---

## 📐 Architecture Overview

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│  User provisioning portal │────▶│ Automated metadata processing services/Automated metadata processing services│────▶│  RDT-Client  │
│  (Requests) │     │ (3 tiers ea.)│     │  (DL Bridge) │
└─────────────┘     └──────┬───────┘     └──────┬───────┘
                           │                     │
                    ┌──────▼───────┐     ┌───────▼──────┐
                    │   data ingestion pipelines   │     │   Remote object storage MC  │
                    │  (Indexers)  │     │ (WebDAV→STRM)│
                    └──────────────┘     └───────┬──────┘
                                                 │
                                         ┌───────▼──────┐
                                         │ strm-router  │
                                         │ (Tier Sort)  │
                                         └───────┬──────┘
                                                 │
                              ┌───────────────────┼───────────────────┐
                              ▼                   ▼                   ▼
                      Tier1_1080p           Tier2_4K            Tier3_Max
                              └───────────────────┼───────────────────┘
                                                  │
                                          ┌───────▼──────┐
                                          │   open-source data streaming portal   │
                                          │  (Playback)  │
                                          └──────────────┘
```

---

## 🚀 Quick Start

### 1. Prepare the Host

```bash
# Create required directories
sudo mkdir -p /mnt/media/{remote-object-storage_mount,downloads}
sudo mkdir -p /mnt/media/libraries/{Tier1_1080p,Tier2_4K,Tier3_Max}
sudo chown -R 1000:1000 /mnt/media

# Clone this repo to your server
cd /opt && git clone <this-repo> media-server && cd media-server
```

### 2. Spin Up the Stack

```bash
docker compose up -d
```

### 3. Verify All Services

```bash
docker compose ps
docker compose logs -f strm-router  # Watch the router in action
```

### 4. Service URLs

| Service        | URL                          | Purpose              |
|----------------|------------------------------|----------------------|
| open-source data streaming portal       | `http://<IP>:8096`           | Media playback       |
| User provisioning portal     | `http://<IP>:5055`           | User requests        |
| data ingestion pipelines       | `http://<IP>:9696`           | Indexer management   |
| Automated metadata processing services 1080p   | `http://<IP>:7878`           | Movies — HD tier     |
| Automated metadata processing services 4K      | `http://<IP>:7879`           | Movies — 4K tier     |
| Automated metadata processing services Max     | `http://<IP>:7880`           | Movies — REMUX tier  |
| Automated metadata processing services 1080p   | `http://<IP>:8989`           | TV — HD tier         |
| Automated metadata processing services 4K      | `http://<IP>:8990`           | TV — 4K tier         |
| Automated metadata processing services Max     | `http://<IP>:8991`           | TV — REMUX tier      |
| RDT-Client     | `http://<IP>:6500`           | Download bridge      |

---

## 🇩🇪 German / Dual-Language Configuration

This is the most critical configuration section. These custom formats and regex patterns ensure your Automated metadata processing services/Automated metadata processing services instances **only grab German or Dual-Language (DL)** releases.

---

### data ingestion pipelines — Indexer-Level Filtering

In **data ingestion pipelines → Indexers → (each indexer) → Edit → Advanced**:

Set the **Required** field on each indexer to restrict results at the search level:

```
german|deutsch|dl|dual|german.dl|german.dual
```

This ensures data ingestion pipelines only returns results containing these tags to Automated metadata processing services/Automated metadata processing services.

---

### Automated metadata processing services & Automated metadata processing services — Custom Formats

Navigate to **Settings → Custom Formats → + (Add)** in each Automated metadata processing services/Automated metadata processing services instance.

---

#### Custom Format 1: "German DL" (REQUIRED — Score: +1000)

This format **positively scores** releases that contain German language tags.

```json
{
  "name": "German DL",
  "includeCustomFormatWhenRenaming": false,
  "specifications": [
    {
      "name": "German Language Tag",
      "implementation": "ReleaseTitleSpecification",
      "negate": false,
      "required": false,
      "fields": {
        "value": "\\b(GERMAN|DEUTSCH|DL|DUAL)\\b"
      }
    },
    {
      "name": "German Language Flag",
      "implementation": "LanguageSpecification",
      "negate": false,
      "required": false,
      "fields": {
        "value": 4
      }
    }
  ]
}
```

> **Note:** `"value": 4` is the internal ID for German in Automated metadata processing services/Automated metadata processing services's language list.

---

#### Custom Format 2: "NOT German" (REJECTION — Score: -10000)

This format **rejects** any release that does NOT have a German tag. This is the safety net.

```json
{
  "name": "NOT German",
  "includeCustomFormatWhenRenaming": false,
  "specifications": [
    {
      "name": "No German Tag in Title",
      "implementation": "ReleaseTitleSpecification",
      "negate": true,
      "required": true,
      "fields": {
        "value": "\\b(GERMAN|DEUTSCH|DL|DUAL|DE)\\b"
      }
    },
    {
      "name": "No German Language Flag",
      "implementation": "LanguageSpecification",
      "negate": true,
      "required": true,
      "fields": {
        "value": 4
      }
    }
  ]
}
```

---

#### Custom Format 3: "German DL Preferred" (BONUS — Score: +500)

Bonus points for explicitly **Dual-Language** releases (both German + English audio).

```json
{
  "name": "German DL Preferred",
  "includeCustomFormatWhenRenaming": false,
  "specifications": [
    {
      "name": "Dual Language Tag",
      "implementation": "ReleaseTitleSpecification",
      "negate": false,
      "required": true,
      "fields": {
        "value": "\\b(DL|DUAL|GERMAN\\.DL|GERMAN\\.DUAL)\\b"
      }
    }
  ]
}
```

---

### Applying Custom Format Scores

Navigate to **Settings → Quality Profiles → (Your Profile) → Custom Formats** and set scores:

| Custom Format         | Score    | Purpose                              |
|-----------------------|----------|--------------------------------------|
| German DL             | `+1000`  | Strongly prefer German releases      |
| NOT German            | `-10000` | Hard-reject non-German releases      |
| German DL Preferred   | `+500`   | Bonus for dual-audio (DE+EN)         |

Set the **Minimum Custom Format Score** to `1` in the quality profile. This ensures nothing without at least a German tag can be downloaded.

---

### Tier-Specific Quality Profiles

#### Automated metadata processing services/Automated metadata processing services 1080p (Ports 7878 / 8989)

| Quality    | Allowed |
|------------|---------|
| Bluray-1080p | ✅     |
| WEB-DL 1080p | ✅     |
| HDTV-1080p   | ✅     |
| WEBRip-1080p | ✅     |
| Everything else | ❌  |

#### Automated metadata processing services/Automated metadata processing services 4K (Ports 7879 / 8990)

| Quality       | Allowed |
|---------------|---------|
| Bluray-2160p  | ✅      |
| WEB-DL 2160p  | ✅      |
| WEBRip-2160p  | ✅      |
| REMUX-2160p   | ❌ (handled by Max) |
| Everything else | ❌   |

#### Automated metadata processing services/Automated metadata processing services Max (Ports 7880 / 8991)

| Quality       | Allowed |
|---------------|---------|
| REMUX-2160p   | ✅      |
| REMUX-1080p   | ✅      |
| Bluray-2160p  | ✅ (fallback) |
| Everything else | ❌   |

---

### Additional Regex for Automated metadata processing services Release Profiles

If using Automated metadata processing services v3 (legacy), create **Release Profiles** under **Settings → Profiles → Release Profiles**:

**Must Contain:**
```
/\b(GERMAN|DEUTSCH|DL|DUAL)\b/i
```

**Must Not Contain:**
```
/\b(FRENCH|ITALIAN|SPANISH|PORTUGUESE|POLISH|CZECH|DUTCH|HINDI|KOREAN|CHINESE|JAPANESE|THAI|ARABIC|TURKISH|RUSSIAN)(?!.*\b(GERMAN|DL|DUAL))\b/i
```

> This prevents grabbing a "FRENCH.DL" release that has no German audio.

---

## 🔧 strm-router — How It Works

The `strm-router` container uses Python's `watchdog` library to monitor `/mnt/remote-object-storage_mount` in real-time:

| Filename Contains | Tier Destination             |
|-------------------|------------------------------|
| `REMUX`           | `/mnt/libraries/Tier3_Max/`  |
| `2160p` or `4K`   | `/mnt/libraries/Tier2_4K/`   |
| `1080p`           | `/mnt/libraries/Tier1_1080p/`|
| (no match)        | `/mnt/libraries/Tier1_1080p/`|

**Priority:** REMUX > 4K > 1080p > fallback. A "2160p.REMUX" file goes to Tier3, not Tier2.

---

## ⚠️ Critical: Memory Management

All .NET containers (Automated metadata processing services, Automated metadata processing services, data ingestion pipelines) are configured with:

```yaml
environment:
  COMPlus_gcServer: "0"                    # Workstation GC (not Server GC)
  COMPlus_GCHeapHardLimit: "0x10000000"    # 256 MB hard heap limit
```

This prevents .NET's aggressive Server GC from consuming all 4GB of RAM and triggering OOM kills.

**Monitor memory usage:**
```bash
docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}"
```

---

## 🔄 Maintenance Commands

```bash
# Update all containers
docker compose pull && docker compose up -d

# View logs for a specific service
docker compose logs -f automated-metadata-processing-services-1080p

# Restart a single service
docker compose restart automated-metadata-processing-services-4k

# Full teardown (preserves config volumes)
docker compose down

# Nuclear option (removes everything including volumes)
docker compose down -v
```

---

## 📁 Directory Structure

```
/opt/media-server/
├── docker-compose.yml
├── strm-router/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── strm_router.py
├── config/
│   ├── data-streaming-portal/
│   ├── user-provisioning-portal/
│   ├── data-ingestion-pipelines/
│   ├── automated-metadata-processing-services-1080p/
│   ├── automated-metadata-processing-services-4k/
│   ├── automated-metadata-processing-services-max/
│   ├── automated-metadata-processing-services-1080p/
│   ├── automated-metadata-processing-services-4k/
│   ├── automated-metadata-processing-services-max/
│   ├── rdt-client/
│   └── remote-object-storage/
└── README.md

/mnt/media/
├── remote-object-storage_mount/          ← Remote object storage WebDAV .strm output
├── downloads/             ← RDT-Client download staging
└── libraries/
    ├── Tier1_1080p/       ← open-source data streaming portal Library: HD
    ├── Tier2_4K/          ← open-source data streaming portal Library: 4K
    └── Tier3_Max/         ← open-source data streaming portal Library: REMUX/Max
```
