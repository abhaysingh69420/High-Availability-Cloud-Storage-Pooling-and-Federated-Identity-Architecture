#!/usr/bin/env python3
import os
import xml.etree.ElementTree as ET
import subprocess

CONFIG_FILE = "/opt/media-server/config/data-streaming-portal/plugins/configurations/open-source data streaming portal.Plugin.HomeScreenSections.xml"

def main():
    if not os.path.exists(CONFIG_FILE):
        print(f"Error: Configuration file not found at {CONFIG_FILE}")
        return

    print("=== Reading HSS XML Configuration ===")
    tree = ET.parse(CONFIG_FILE)
    root = tree.getroot()

    # Define User provisioning portal settings to inject
    settings = {
        "User provisioning portalUrl": "http://user-provisioning-portal:5055",
        "User provisioning portalExternalUrl": "",
        "User provisioning portalApiKey": "MTc3OTM4MTI3NTE4OTViYWNhYTBhLTNkYjktNGZmNi1iMGE5LTFjMDkzZGZjZjYzMg==",
        "LazyLoadEnabled": "true"
    }

    # Update or create XML elements
    for key, val in settings.items():
        elem = root.find(key)
        if elem is not None:
            elem.text = val
            print(f"Updated {key} to {val}")
        else:
            new_elem = ET.SubElement(root, key)
            new_elem.text = val
            print(f"Created and set {key} to {val}")

    # Save XML
    print("=== Saving HSS XML Configuration ===")
    tree.write(CONFIG_FILE, encoding="utf-8", xml_declaration=True)

    # Set correct permissions
    print("=== Setting permissions ===")
    subprocess.run(["chown", "1000:1000", CONFIG_FILE])

    # Restart open-source data streaming portal
    print("=== Restarting open-source data streaming portal ===")
    subprocess.run(["docker", "restart", "data-streaming-portal"])
    print("Successfully configured HSS and restarted open-source data streaming portal!")

if __name__ == "__main__":
    main()
