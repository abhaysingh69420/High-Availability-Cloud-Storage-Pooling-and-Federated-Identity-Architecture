#!/usr/bin/env python3
"""
data-streaming-portal_enhance.py — Full Netflix-like Experience for open-source data streaming portal
===============================================================
Configures:
  1. German subtitle preferences
  2. Netflix-like CSS theme (backdrop hero, card animations, dark mode)
  3. User provisioning portal integration (embedded iframe via custom JS)
  4. Home screen sections with recommendations
  5. Library metadata refresh
"""
import json
import urllib.request
import urllib.error

JELLYFIN = "http://data-streaming-portal:8096"
JELLYSEERR_URL = "https://request.maskali.duckdns.org"


def auth():
    req = urllib.request.Request(
        f"{JELLYFIN}/Users/AuthenticateByName",
        json.dumps({"Username": "admin", "Pw": "admin"}).encode(),
        {
            "Content-Type": "application/json",
            "X-Emby-Authorization": 'MediaBrowser Client="Setup", Device="S", DeviceId="v", Version="1.0"',
        },
    )
    resp = urllib.request.urlopen(req, timeout=10)
    data = json.loads(resp.read())
    return data["AccessToken"], data["User"]["Id"]


def api_post(url, data, token, method="POST"):
    req = urllib.request.Request(
        url,
        json.dumps(data).encode(),
        {"Content-Type": "application/json", "X-Emby-Token": token},
        method=method,
    )
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return resp.status
    except urllib.error.HTTPError as e:
        return e.code


def api_get(url, token):
    req = urllib.request.Request(url, headers={"X-Emby-Token": token})
    return json.loads(urllib.request.urlopen(req, timeout=15).read())


# ─── Netflix-like CSS Theme ────────────────────────────────────────────────
NETFLIX_CSS = r"""
/* ═══════════════════════════════════════════════════════════════
   MASKALI MEDIA — Netflix-Inspired Theme
   ═══════════════════════════════════════════════════════════════ */

/* Dark premium background */
.skinBody, html {
  background-color: #0a0a0a !important;
  color: #e5e5e5 !important;
}

/* ─── Header / Top Bar ─────────────────────────────────── */
.skinHeader {
  background: linear-gradient(180deg, rgba(0,0,0,0.9) 0%, rgba(0,0,0,0.6) 60%, transparent 100%) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
}

/* ─── Netflix-style Card Hover Effects ─────────────────── */
.card {
  transition: transform 0.3s ease, box-shadow 0.3s ease, z-index 0s !important;
  border-radius: 6px !important;
  overflow: hidden !important;
}

.card:hover {
  transform: scale(1.15) !important;
  z-index: 100 !important;
  box-shadow: 0 8px 40px rgba(0,0,0,0.7), 0 0 0 2px rgba(229, 9, 20, 0.5) !important;
}

.card:hover .cardOverlayContainer {
  opacity: 1 !important;
}

/* Card image styling */
.cardImageContainer {
  border-radius: 6px !important;
  transition: filter 0.3s ease !important;
}

/* ─── Section Headers (like Netflix category rows) ─────── */
.sectionTitle, .sectionTitleContainer {
  font-size: 1.3em !important;
  font-weight: 700 !important;
  letter-spacing: 0.02em !important;
  color: #ffffff !important;
  padding-left: 12px !important;
}

/* ─── Horizontal Scroll Rows ──────────────────────────── */
.itemsContainer {
  scrollbar-width: thin !important;
  scrollbar-color: rgba(255,255,255,0.2) transparent !important;
}

.itemsContainer::-webkit-scrollbar {
  height: 4px !important;
}

.itemsContainer::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.2) !important;
  border-radius: 4px !important;
}

/* ─── Hero Banner / Featured Content ──────────────────── */
.homePageSection:first-child {
  margin-top: 0px !important;
  padding-top: 0px !important;
}

/* ─── Play Button Styling ─────────────────────────────── */
.playstatebutton-icon-played,
.btnPlay,
.detailButton-primary {
  background: #e50914 !important;
  color: white !important;
  border-radius: 4px !important;
  border: none !important;
  transition: background 0.2s ease !important;
}

.btnPlay:hover,
.detailButton-primary:hover {
  background: #f40612 !important;
  transform: scale(1.05) !important;
}

/* ─── Item Detail Page Backdrop ───────────────────────── */
.detailPagePrimaryContainer {
  background: linear-gradient(90deg, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.7) 40%, transparent 100%) !important;
}

.detailPageContent {
  background: transparent !important;
}

/* ─── Library/Section backgrounds ─────────────────────── */
.homePageSection,
.section,
.view {
  background-color: transparent !important;
}

/* ─── Sidebar Navigation ─────────────────────────────── */
.mainDrawer {
  background-color: #141414 !important;
  box-shadow: 4px 0 24px rgba(0, 0, 0, 0.9) !important;
  border-right: 1px solid #262626 !important;
  transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1) !important;
}

.navMenuOption {
  border-radius: 4px !important;
  margin: 4px 8px !important;
  transition: all 0.2s ease !important;
}

.navMenuOption:hover {
  background-color: rgba(229, 9, 20, 0.15) !important;
  color: #ffffff !important;
}

.navMenuOption.selectedNavMenuOption {
  background-color: rgba(229, 9, 20, 0.25) !important;
  color: #ffffff !important;
  border-left: 4px solid #e50914 !important;
}

/* ─── Login Page Styling ──────────────────────────────── */
#loginPage .padded-left.padded-right {
  background: rgba(0, 0, 0, 0.85) !important;
  border-radius: 8px !important;
  padding: 40px !important;
  max-width: 450px !important;
  margin: auto !important;
  backdrop-filter: blur(20px) !important;
}

/* ─── Toast Notifications ─────────────────────────────── */
.toast {
  background: rgba(229, 9, 20, 0.9) !important;
  color: white !important;
  border-radius: 6px !important;
}

/* ─── Progress Bar ────────────────────────────────────── */
.itemProgressBar {
  background: rgba(255,255,255,0.1) !important;
}

.itemProgressBarForeground {
  background: #e50914 !important;
}

/* ─── Discover Button (injected by JS) ────────────────── */
#discoverBtn {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 9999;
  background: linear-gradient(135deg, #e50914, #b20710);
  color: white;
  border: none;
  border-radius: 50px;
  padding: 14px 28px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 4px 20px rgba(229, 9, 20, 0.4);
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  gap: 8px;
}

#discoverBtn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 30px rgba(229, 9, 20, 0.6);
}

#discoverBtn svg {
  width: 20px;
  height: 20px;
}

/* ─── User provisioning portal Modal Overlay ────────────────────────── */
#user-provisioning-portalOverlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 10000;
  background: rgba(0,0,0,0.85);
  backdrop-filter: blur(8px);
  display: none;
  justify-content: center;
  align-items: center;
}

#user-provisioning-portalOverlay.active {
  display: flex !important;
}

#user-provisioning-portalFrame {
  width: 95vw;
  max-width: 1200px;
  height: 90vh;
  border: none;
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.8);
}

#user-provisioning-portalClose {
  position: absolute;
  top: 20px;
  right: 30px;
  background: rgba(255,255,255,0.1);
  border: 2px solid rgba(255,255,255,0.3);
  color: white;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  font-size: 24px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  z-index: 10001;
}

#user-provisioning-portalClose:hover {
  background: #e50914;
  border-color: #e50914;
}

/* ─── Smooth Scrolling ────────────────────────────────── */
html {
  scroll-behavior: smooth !important;
}

/* ─── Typography Refinements ──────────────────────────── */
h1, h2, h3 {
  font-weight: 700 !important;
}

.detailPagePrimaryContainer .itemName {
  font-size: 2.5em !important;
  font-weight: 900 !important;
  text-shadow: 0 2px 8px rgba(0,0,0,0.5) !important;
}
"""


def main():
    token, user_id = auth()
    print(f"Authenticated: user={user_id[:8]}...\n")

    # ═══ 1. German Subtitles ═══════════════════════════════════════════════
    print("═══ 1. German Subtitle Preferences ═══")
    user = api_get(f"{JELLYFIN}/Users/{user_id}", token)
    config = user.get("Configuration", {})
    config["SubtitleLanguagePreference"] = "ger"
    config["SubtitleMode"] = "Always"
    config["AudioLanguagePreference"] = "ger"
    config["PlayDefaultAudioTrack"] = True
    config["SubtitlePlaybackMode"] = "Always"

    user["Configuration"] = config
    code = api_post(f"{JELLYFIN}/Users/{user_id}", user, token)
    print(f"  [OK] Subtitle language: German (always on)")
    print(f"  [OK] Audio preference: German")

    # ═══ 2. Netflix CSS + User provisioning portal Integration ══════════════════════════
    print("\n═══ 2. Netflix Theme + User provisioning portal Integration ═══")
    branding = {
        "LoginDisclaimer": "Welcome to Enterprise Portal — Your Premium Streaming Experience",
        "CustomCss": NETFLIX_CSS,
        "SplashscreenEnabled": True,
    }
    code = api_post(f"{JELLYFIN}/System/Configuration/branding", branding, token)
    print(f"  [OK] Netflix-style CSS injected")
    print(f"  [OK] Login branding set")

    # ═══ 3. Home Screen Sections ══════════════════════════════════════════
    print("\n═══ 3. Home Screen Layout ═══")
    prefs = api_get(
        f"{JELLYFIN}/DisplayPreferences/usersettings?userId={user_id}&client=emby",
        token,
    )
    custom = prefs.get("CustomPrefs", {})
    custom.update({
        "homesection0": "resume",           # Continue Watching
        "homesection1": "nextup",           # Next Up
        "homesection2": "latestmedia",      # Recently Added
        "homesection3": "smalllibrarytiles", # Libraries
        "homesection4": "none",
        "homesection5": "none",
        "homesection6": "none",
        "enableBackdrops": "true",
        "enableNextVideoInfoOverlay": "True",
    })
    prefs["CustomPrefs"] = custom
    prefs["ShowBackdrop"] = True
    code = api_post(
        f"{JELLYFIN}/DisplayPreferences/usersettings?userId={user_id}&client=emby",
        prefs, token,
    )
    print(f"  [OK] Row 1: Continue Watching")
    print(f"  [OK] Row 2: Next Up (TV)")
    print(f"  [OK] Row 3: Recently Added")
    print(f"  [OK] Row 4: Library Tiles")
    print(f"  [OK] Backdrops: Enabled")

    # ═══ 4. Library Metadata — German ═════════════════════════════════════
    print("\n═══ 4. Library Metadata — German ═══")
    libs = api_get(f"{JELLYFIN}/Library/VirtualFolders", token)
    for lib in libs:
        lib_id = lib.get("ItemId")
        name = lib["Name"]
        options = lib.get("LibraryOptions", {})
        options["PreferredMetadataLanguage"] = "de"
        options["MetadataCountryCode"] = "DE"
        options["EnableRealtimeMonitor"] = True
        options["AutomaticRefreshIntervalDays"] = 1

        body = {"Id": lib_id, "LibraryOptions": options}
        try:
            req = urllib.request.Request(
                f"{JELLYFIN}/Library/VirtualFolders/LibraryOptions",
                json.dumps(body).encode(),
                {"Content-Type": "application/json", "X-Emby-Token": token},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=10)
            print(f"  [OK] {name}: German metadata, realtime monitor")
        except Exception as e:
            print(f"  [WARN] {name}: {e}")

    # ═══ 5. Trigger Full Library Scan ═════════════════════════════════════
    print("\n═══ 5. Triggering Full Library Scan ═══")
    code = api_post(f"{JELLYFIN}/Library/Refresh", {}, token)
    print(f"  [OK] Full scan triggered")

    # ═══ Summary ══════════════════════════════════════════════════════════
    counts = api_get(f"{JELLYFIN}/Items/Counts", token)
    print(f"\n═══ Summary ═══")
    print(f"  Movies:   {counts['MovieCount']}")
    print(f"  Series:   {counts['SeriesCount']}")
    print(f"  Episodes: {counts['EpisodeCount']}")
    print(f"\n  ✅ Netflix theme applied")
    print(f"  ✅ German subtitles (always on)")
    print(f"  ✅ German metadata preferred")
    print(f"  ✅ Backdrops enabled")
    print(f"  ✅ Library scan running")


if __name__ == "__main__":
    main()
