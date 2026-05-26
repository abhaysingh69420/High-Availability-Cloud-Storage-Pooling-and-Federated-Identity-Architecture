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

    # Clear User provisioning portalExternalUrl so that HSS uses the embedded in-app request modal
    elem = root.find("User provisioning portalExternalUrl")
    if elem is not None:
        elem.text = ""
        print("Cleared User provisioning portalExternalUrl (set to empty)")
    else:
        new_elem = ET.SubElement(root, "User provisioning portalExternalUrl")
        new_elem.text = ""
        print("Created and cleared User provisioning portalExternalUrl")

    # Save XML
    print("=== Saving HSS XML Configuration ===")
    tree.write(CONFIG_FILE, encoding="utf-8", xml_declaration=True)

    # Set correct permissions
    print("=== Setting permissions ===")
    subprocess.run(["chown", "1000:1000", CONFIG_FILE])

    # Restart open-source data streaming portal
    print("=== Restarting open-source data streaming portal ===")
    subprocess.run(["docker", "restart", "data-streaming-portal"])
    print("Successfully updated HSS external URL and restarted open-source data streaming portal!")

if __name__ == "__main__":
    main()
