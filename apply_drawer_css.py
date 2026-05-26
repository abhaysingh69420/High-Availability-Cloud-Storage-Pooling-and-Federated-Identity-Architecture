#!/usr/bin/env python3
import urllib.request
import json
import ssl

JELLYFIN = "https://data-streaming-portal.maskali.duckdns.org"

CUSTOM_CSS = """
/* =======================================================
   MASKALI MEDIA — Premium Theme (Netflix Dark & Sidebar)
   ======================================================= */

/* Dark premium background */
.skinBody, html {
  background-color: #0a0a0a !important;
  color: #e5e5e5 !important;
}

/* Header / Top Bar */
.skinHeader {
  background: linear-gradient(180deg, rgba(0,0,0,0.9) 0%, rgba(0,0,0,0.6) 60%, transparent 100%) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
}

/* Netflix-style Card Hover Effects */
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

/* Section Headers (like Netflix category rows) */
.sectionTitle, .sectionTitleContainer {
  font-size: 1.3em !important;
  font-weight: 700 !important;
  letter-spacing: 0.02em !important;
  color: #ffffff !important;
  padding-left: 12px !important;
}

/* Horizontal Scroll Rows */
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

/* Play Button Styling */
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

/* Item Detail Page Backdrop */
.detailPagePrimaryContainer {
  background: linear-gradient(90deg, rgba(0,0,0,0.95) 0%, rgba(0,0,0,0.7) 40%, transparent 100%) !important;
}

.detailPageContent {
  background: transparent !important;
}

/* Library/Section backgrounds */
.homePageSection,
.section,
.view {
  background-color: transparent !important;
}

/* Sidebar Navigation */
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

/* Smooth Scrolling */
html {
  scroll-behavior: smooth !important;
}

/* Typography Refinements */
h1, h2, h3 {
  font-weight: 700 !important;
}

.detailPagePrimaryContainer .itemName {
  font-size: 2.5em !important;
  font-weight: 900 !important;
  text-shadow: 0 2px 8px rgba(0,0,0,0.5) !important;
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
  -webkit-backdrop-filter: blur(8px);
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
  background: #141414;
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

/* Spacing safeguards to keep home sections below sticky blurred header */
.homeSectionsContainer {
  padding-top: 50px !important;
}

.homePageSection:first-child {
  margin-top: 4.5em !important;
}
"""

def main():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    print("=== Authenticating to open-source data streaming portal ===")
    req_auth = urllib.request.Request(
        f"{JELLYFIN}/Users/AuthenticateByName",
        json.dumps({"Username": "admin", "Pw": "admin"}).encode(),
        {
            "Content-Type": "application/json",
            "X-Emby-Authorization": 'MediaBrowser Client="VerificationScript", Device="Server", DeviceId="css", Version="1.0"'
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req_auth, context=ctx) as resp:
            auth_res = json.loads(resp.read().decode())
            token=<YOUR_OIDC_SECRET_HERE>
            print("Successfully authenticated!")
    except Exception as e:
        print(f"Failed to authenticate: {e}")
        return

    print("\n=== Fetching current branding config ===")
    req_get = urllib.request.Request(
        f"{JELLYFIN}/System/Configuration/branding",
        headers={"X-Emby-Token": token}
    )
    
    try:
        with urllib.request.urlopen(req_get, context=ctx) as resp:
            branding = json.loads(resp.read().decode())
    except Exception as e:
        print(f"Failed to fetch branding: {e}")
        return

    # Update CSS
    branding["CustomCss"] = CUSTOM_CSS
    print("\n=== Applying Premium Unified Theme CSS ===")
    
    req_post = urllib.request.Request(
        f"{JELLYFIN}/System/Configuration/branding",
        json.dumps(branding).encode(),
        {
            "Content-Type": "application/json",
            "X-Emby-Token": token
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req_post, context=ctx) as resp:
            if resp.getcode() == 204 or resp.getcode() == 200:
                print("Custom CSS successfully applied!")
            else:
                print(f"API returned status code: {resp.getcode()}")
    except Exception as e:
        print(f"Failed to save branding config: {e}")

if __name__ == "__main__":
    main()
