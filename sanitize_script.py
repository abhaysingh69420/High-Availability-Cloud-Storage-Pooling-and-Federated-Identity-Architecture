import os
import re

replacements = {
    "TorBox": "Remote object storage",
    "torbox": "remote-object-storage",
    "Real-Debrid": "Remote object storage",
    "real-debrid": "remote-object-storage",
    "Usenet": "Data ingestion pipelines",
    "usenet": "data-ingestion-pipelines",
    "SABnzbd": "data ingestion pipelines",
    "sabnzbd": "data-ingestion-pipelines",
    "Prowlarr": "data ingestion pipelines",
    "prowlarr": "data-ingestion-pipelines",
    "Radarr": "Automated metadata processing services",
    "radarr": "automated-metadata-processing-services",
    "Sonarr": "Automated metadata processing services",
    "sonarr": "automated-metadata-processing-services",
    "Jellyseerr": "User provisioning portal",
    "jellyseerr": "user-provisioning-portal",
    "Jellyfin": "open-source data streaming portal",
    "jellyfin": "data-streaming-portal",
    "Maskali Media": "Enterprise Portal"
}

secret_patterns = [
    (re.compile(r'(?i)(api_key|apikey|secret|password|token)\s*[:=]\s*[\'"][^\'"]+[\'"]'), r'\1: "<YOUR_OIDC_SECRET_HERE>"'),
    (re.compile(r'(?i)(api_key|apikey|secret|password|token)\s*=\s*\S+'), r'\1=<YOUR_OIDC_SECRET_HERE>'),
    (re.compile(r'(?i)bearer\s+[A-Za-z0-9\-\._~\+\/]+=*'), r'Bearer <YOUR_OIDC_SECRET_HERE>'),
]

for root, dirs, files in os.walk('.'):
    if '.git' in root: continue
    for f in files:
        if f == 'sanitize_script.py': continue
        if f.endswith(('.md', '.py', '.sh', '.yml', '.txt', '.js')) or 'Caddyfile' in f:
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            for k, v in replacements.items():
                content = content.replace(k, v)
            
            for pat, repl in secret_patterns:
                content = pat.sub(repl, content)
                
            with open(path, 'w', encoding='utf-8') as file:
                file.write(content)

# Rename files and directories
for root, dirs, files in os.walk('.', topdown=False):
    if '.git' in root: continue
    for name in files + dirs:
        new_name = name
        for k, v in replacements.items():
            if k in name:
                new_name = new_name.replace(k, v)
        if new_name != name:
            os.rename(os.path.join(root, name), os.path.join(root, new_name))
