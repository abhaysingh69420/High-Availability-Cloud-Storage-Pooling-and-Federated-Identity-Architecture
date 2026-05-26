#!/usr/bin/env python3
import urllib.request
import json
import ssl

JELLYSEERR_URL = "https://request.maskali.duckdns.org/api/v1"
API_KEY: "<YOUR_OIDC_SECRET_HERE>"

RADARR_SERVERS = [
    {
        "name": "Automated metadata processing services-1080p",
        "hostname": "automated-metadata-processing-services-1080p",
        "port": 7878,
        "apiKey": "a5c568ffc6044aaca3af133a7e6453cf",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 6,
        "activeProfileName": "HD - 720p/1080p",
        "activeDirectory": "/mnt/media/downloads",
        "is4k": False,
        "minimumAvailability": "released",
        "isDefault": True,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    },
    {
        "name": "Automated metadata processing services-4K",
        "hostname": "automated-metadata-processing-services-4k",
        "port": 7878,
        "apiKey": "141af98a013a49ef890d171bca3203e4",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 5,
        "activeProfileName": "WEB 2160p",
        "activeDirectory": "/mnt/media/downloads",
        "is4k": True,
        "minimumAvailability": "released",
        "isDefault": False,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    },
    {
        "name": "Automated metadata processing services-Max",
        "hostname": "automated-metadata-processing-services-max",
        "port": 7878,
        "apiKey": "aa26e5c89e64426189e0d2fe2d2d5c1b",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 1,
        "activeProfileName": "Any",
        "activeDirectory": "/mnt/media/downloads",
        "is4k": True,
        "minimumAvailability": "released",
        "isDefault": False,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    }
]

SONARR_SERVERS = [
    {
        "name": "Automated metadata processing services-1080p",
        "hostname": "automated-metadata-processing-services-1080p",
        "port": 8989,
        "apiKey": "956b868f279a44b7a2f9d222f4aec707",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 4,
        "activeProfileName": "HD-1080p",
        "activeDirectory": "/mnt/media/downloads",
        "enableSeasonFolders": True,
        "is4k": False,
        "activeAnimeProfileId": 4,
        "activeAnimeProfileName": "HD-1080p",
        "activeAnimeDirectory": "/mnt/media/downloads",
        "activeAnimeLanguageProfileId": 1,
        "activeLanguageProfileId": 1,
        "isDefault": True,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    },
    {
        "name": "Automated metadata processing services-4K",
        "hostname": "automated-metadata-processing-services-4k",
        "port": 8989,
        "apiKey": "2431f50b36ce4710b455863ce1a67882",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 5,
        "activeProfileName": "Ultra-HD",
        "activeDirectory": "/mnt/media/downloads",
        "enableSeasonFolders": True,
        "is4k": True,
        "activeAnimeProfileId": 5,
        "activeAnimeProfileName": "Ultra-HD",
        "activeAnimeDirectory": "/mnt/media/downloads",
        "activeAnimeLanguageProfileId": 1,
        "activeLanguageProfileId": 1,
        "isDefault": False,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    },
    {
        "name": "Automated metadata processing services-Max",
        "hostname": "automated-metadata-processing-services-max",
        "port": 8989,
        "apiKey": "ac15147060634b89b3232d9f896b57ed",
        "useSsl": False,
        "baseUrl": "",
        "activeProfileId": 1,
        "activeProfileName": "Any",
        "activeDirectory": "/mnt/media/downloads",
        "enableSeasonFolders": True,
        "is4k": True,
        "activeAnimeProfileId": 1,
        "activeAnimeProfileName": "Any",
        "activeAnimeDirectory": "/mnt/media/downloads",
        "activeAnimeLanguageProfileId": 1,
        "activeLanguageProfileId": 1,
        "isDefault": False,
        "externalUrl": "",
        "syncEnabled": True,
        "preventSearch": False
    }
]

def make_request(endpoint, data=None, method="GET"):
    ctx = ssl._create_unverified_context()
    url = f"{JELLYSEERR_URL}{endpoint}"
    headers = {
        "X-Api-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req, context=ctx) as response:
            res_body = response.read().decode("utf-8")
            return json.loads(res_body) if res_body else {}
    except urllib.error.HTTPError as e:
        print(f"HTTP Error {e.code} requesting {endpoint}: {e.read().decode('utf-8')}")
        return None
    except Exception as e:
        print(f"Error requesting {endpoint}: {e}")
        return None

def main():
    print("=== Configuring Automated metadata processing services Servers in User provisioning portal ===")
    for server in RADARR_SERVERS:
        print(f"Adding {server['name']}...")
        res = make_request("/settings/automated-metadata-processing-services", data=server, method="POST")
        if res is not None:
            print(f"Successfully added {server['name']}!")
        else:
            print(f"Failed to add {server['name']}.")

    print("\n=== Configuring Automated metadata processing services Servers in User provisioning portal ===")
    for server in SONARR_SERVERS:
        print(f"Adding {server['name']}...")
        res = make_request("/settings/automated-metadata-processing-services", data=server, method="POST")
        if res is not None:
            print(f"Successfully added {server['name']}!")
        else:
            print(f"Failed to add {server['name']}.")

    print("\n=== Verifying User provisioning portal Settings ===")
    automated-metadata-processing-services_list = make_request("/settings/automated-metadata-processing-services")
    automated-metadata-processing-services_list = make_request("/settings/automated-metadata-processing-services")
    print("Configured Automated metadata processing services servers:", [s.get("name") for s in automated-metadata-processing-services_list] if automated-metadata-processing-services_list else "None")
    print("Configured Automated metadata processing services servers:", [s.get("name") for s in automated-metadata-processing-services_list] if automated-metadata-processing-services_list else "None")

if __name__ == "__main__":
    main()
