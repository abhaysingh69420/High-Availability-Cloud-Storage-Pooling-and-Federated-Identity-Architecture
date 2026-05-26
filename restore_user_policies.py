#!/usr/bin/env python3
import urllib.request
import json
import ssl

JELLYFIN = "https://data-streaming-portal.maskali.duckdns.org"

# Original folder access profiles for your tiered accounts
ORIGINAL_POLICIES = {
    "Philip": {
        "EnableAllFolders": False,
        "EnabledFolders": [
            "cb249f978c1fb0db216517eb7463579b",  # Movies 1080p
            "f96057cfeceb9540f2ccb9517c85a1dd"   # TV 1080p
        ]
    },
    "test4kmax": {
        "EnableAllFolders": False,
        "EnabledFolders": [
            "d66c5bd867a6d85893b512a02d500395",  # Movies Max
            "9ed5443f2babecab35e10dc65cb5570e"   # TV Max
        ]
    }
}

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
            "X-Emby-Authorization": 'MediaBrowser Client="RestoreScript", Device="Server", DeviceId="restore", Version="1.0"'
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

    print("\n=== Fetching all users ===")
    req_users = urllib.request.Request(
        f"{JELLYFIN}/Users",
        headers={"X-Emby-Token": token}
    )
    
    try:
        with urllib.request.urlopen(req_users, context=ctx) as resp:
            users = json.loads(resp.read().decode())
    except Exception as e:
        print(f"Failed to fetch users: {e}")
        return

    for u in users:
        username = u.get("Name")
        user_id = u.get("Id")
        policy = u.get("Policy", {})
        
        if username in ORIGINAL_POLICIES:
            print(f"\n=== Restoring policy for user: {username} ===")
            policy["EnableAllFolders"] = ORIGINAL_POLICIES[username]["EnableAllFolders"]
            policy["EnabledFolders"] = ORIGINAL_POLICIES[username]["EnabledFolders"]
            
            req_post = urllib.request.Request(
                f"{JELLYFIN}/Users/{user_id}/Policy",
                json.dumps(policy).encode(),
                {
                    "Content-Type": "application/json",
                    "X-Emby-Token": token
                },
                method="POST"
            )
            
            try:
                with urllib.request.urlopen(req_post, context=ctx) as resp:
                    if resp.getcode() == 204 or resp.getcode() == 200:
                        print(f"Successfully restored tiered folder access for {username}!")
                    else:
                        print(f"API returned status code: {resp.getcode()} for {username}")
            except Exception as e:
                print(f"Failed to update policy for {username}: {e}")

    print("\n=== Triggering Library Scan ===")
    req_scan = urllib.request.Request(
        f"{JELLYFIN}/Library/Refresh",
        data=b"{}",
        headers={
            "Content-Type": "application/json",
            "X-Emby-Token": token
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req_scan, context=ctx) as resp:
            print("Library refresh triggered successfully!")
    except Exception as e:
        print(f"Failed to trigger library refresh: {e}")

if __name__ == "__main__":
    main()
