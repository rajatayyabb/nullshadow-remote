"""Auto-discover security tools installed on the box.

Instead of hand-writing a wrapper per tool, we scan what's installed and build
a catalog. This is what lets the platform scale to the whole Kali arsenal:
install a new tool -> it shows up here automatically.
"""
import json, os, shutil, subprocess, pathlib

CATALOG = pathlib.Path(__file__).resolve().parent.parent / "config" / "tools.json"

# A seed map of common Kali tools -> category. Discovery keeps any installed
# tool even if it's not in this map (category = "other"); the map just lets us
# apply the confirm-gate policy correctly.
CATEGORY = {
    # information_gathering
    "nmap": "information_gathering", "masscan": "information_gathering",
    "theharvester": "information_gathering", "dnsenum": "information_gathering",
    "whatweb": "information_gathering", "fierce": "information_gathering",
    # vuln analysis
    "nikto": "vuln_analysis", "nuclei": "vuln_analysis", "wpscan": "vuln_analysis",
    # web
    "gobuster": "web", "ffuf": "web", "dirb": "web", "feroxbuster": "web",
    "sqlmap": "web_exploit", "wfuzz": "web",
    # password
    "hydra": "password_attacks", "john": "password_attacks",
    "hashcat": "password_attacks", "medusa": "password_attacks",
    # exploitation
    "msfconsole": "exploitation", "searchsploit": "exploitation",
    # post
    "linpeas": "post_exploitation", "mimikatz": "post_exploitation",
    # forensics / misc
    "binwalk": "forensics", "foremost": "forensics", "volatility": "forensics",
    "wireshark": "sniffing", "tshark": "sniffing",
}


def discover() -> dict:
    found = {}
    # tools from our seed map that are actually installed
    for tool, cat in CATEGORY.items():
        path = shutil.which(tool)
        if path:
            found[tool] = {"category": cat, "path": path}
    # also sweep common bin dirs for anything else executable (category "other")
    for d in ("/usr/bin", "/usr/sbin", "/usr/local/bin"):
        if not os.path.isdir(d):
            continue
        for name in os.listdir(d):
            if name not in found and not name.startswith("."):
                full = os.path.join(d, name)
                if os.path.isfile(full) and os.access(full, os.X_OK):
                    found.setdefault(name, {"category": "other", "path": full})
    CATALOG.write_text(json.dumps(found, indent=2))
    return found


def load() -> dict:
    if CATALOG.exists():
        return json.loads(CATALOG.read_text())
    return discover()


if __name__ == "__main__":
    cat = discover()
    sec = {k: v for k, v in cat.items() if v["category"] != "other"}
    print(f"Discovered {len(cat)} executables; {len(sec)} recognized security tools.")
    for name, meta in sorted(sec.items()):
        print(f"  {name:16} {meta['category']}")
