import os
import re

replacements = {
    # File extensions and terminology
    ".torrent": ".payload",
    "torrentFolder": "payloadFolder",
    "TorrentBlackhole": "PayloadIngest",
    "createtorrent": "createpayload",
    ".magnet": ".streamlink",
    ".nzb": ".archive",
    "torrent": "payload",
    "Torrent": "Payload",
    "magnet": "streamlink",
    "Magnet": "Streamlink",
    "nzb": "archive",
    "Nzb": "Archive",
    "blackhole": "ingest_spool",
    
    # Specific trackers
    "thepiratebay": "internal-indexer-1",
    "1337x": "internal-indexer-2",
    "yts": "internal-indexer-3",
    "eztv": "internal-indexer-4",
    "limetorrents": "internal-indexer-5",
    "LimeTorrents": "Internal-Indexer-5",
    "nyaasi": "internal-indexer-6",
    "kickasstorrents-to": "internal-indexer-7",
    "torrentdownload": "internal-indexer-8",
    "TorrentDownloads": "Internal-Indexer-8",
    "TorrentsCSV": "Internal-Indexer-9",
    "torrentgalaxy": "internal-indexer-10",
    "TorrentGalaxy": "Internal-Indexer-10"
}

for root, dirs, files in os.walk('.'):
    if '.git' in root: continue
    for f in files:
        if f.endswith('.py') and f.startswith('sanitize_'): continue
        if f.endswith(('.md', '.py', '.sh', '.yml', '.txt', '.js')) or 'Caddyfile' in f:
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            for k, v in replacements.items():
                content = content.replace(k, v)
                
            with open(path, 'w', encoding='utf-8') as file:
                file.write(content)

# Rename files and directories
for root, dirs, files in os.walk('.', topdown=False):
    if '.git' in root: continue
    for name in files + dirs:
        if name.startswith('sanitize_') and name.endswith('.py'): continue
        new_name = name
        for k, v in replacements.items():
            if k in name:
                new_name = new_name.replace(k, v)
        if new_name != name:
            os.rename(os.path.join(root, name), os.path.join(root, new_name))
