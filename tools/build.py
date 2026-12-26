#!/usr/bin/env python3
"""Mirror verified, published Joomla update feeds without hosting credentials."""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public"
OWNER = "jeckodevelopment"
PRODUCTS = {
    "jdlearn.xml": ("jd_learn", "pkg_jlms", "package", "pkg_jlms", "release"),
    "jd-image-optimizer.xml": ("jd-image-optimizer", "pkg_jd_imageoptimizer", "package", "pkg_jd_imageoptimizer", "raw:updates.xml"),
    "operaplus-extensions.xml": ("operaplus-extensions", "pkg_operaplus", "package", "pkg_operaplus", "release"),
    "tpl-operaplus.xml": ("tpl_operaplus", "operaplus", "template", "tpl_operaplus", "raw:updates/stable.xml"),
}
VERSION = re.compile(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)")
HEX = re.compile("[0-9a-f]{64}")
USER_AGENT = "Jecko-Development-Update-Feed"
LIMIT_XML = 256 * 1024
LIMIT_ZIP = 128 * 1024 * 1024


def fetch(url, limit, api=False):
    headers = {"User-Agent": USER_AGENT}
    if api:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Non-HTTPS response")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Response exceeds size limit")
    return data


def prepare(name, config):
    repo, element, kind, package, source = config
    slug = OWNER + "/" + repo
    release = json.loads(fetch(f"https://api.github.com/repos/{slug}/releases/latest", 2**20, api=True))
    tag = release["tag_name"]
    version = tag[1:] if tag.startswith("v") else ""
    if release["draft"] or release["prerelease"] or not VERSION.fullmatch(version):
        raise ValueError("Latest release is not a supported stable version")
    base = f"https://github.com/{slug}/releases/download/{tag}/"
    assets = {asset["name"]: asset for asset in release["assets"]}
    package_name = f"{package}-{version}.zip"
    package_url = base + package_name
    asset = assets.get(package_name)
    if not asset or asset["browser_download_url"] != package_url:
        raise ValueError("Expected ZIP missing from stable release")

    if repo == "jd_learn" and version == "1.0.0" and release["id"] == 498684823 and "jdlearn.xml" not in assets:
        # Exact original release only: this public feed was verified at publication.
        xml = (ROOT / "seed" / name).read_bytes()
        if hashlib.sha256(xml).hexdigest() != "474c7b04e20240e8425a4b73de274f78866a512699e9a242a7cecd69245af212":
            raise ValueError("Legacy feed digest mismatch")
    elif source == "release":
        feed_asset_name = "jdlearn.xml" if repo == "jd_learn" else "updates.xml"
        feed_asset = assets.get(feed_asset_name)
        if not feed_asset or feed_asset["browser_download_url"] != base + feed_asset_name:
            raise ValueError("Stable release feed asset missing")
        xml = fetch(base + feed_asset_name, LIMIT_XML)
        if feed_asset.get("digest") and feed_asset["digest"] != "sha256:" + hashlib.sha256(xml).hexdigest():
            raise ValueError("Feed asset digest mismatch")
    else:
        xml = fetch(f"https://raw.githubusercontent.com/{slug}/main/{source.removeprefix('raw:')}", LIMIT_XML)

    if len(xml) > LIMIT_XML or b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise ValueError("Unsupported XML")
    root = ET.fromstring(xml)
    rows = root.findall("update")
    if root.tag != "updates" or len(rows) != 1:
        raise ValueError("Expected one update entry")
    row = rows[0]
    if (row.findtext("element"), row.findtext("type"), row.findtext("client"), row.findtext("version")) != (element, kind, "site", version):
        raise ValueError("Feed identity or version differs from stable release")
    if len(row.findall("downloads/downloadurl")) != 1 or row.findtext("downloads/downloadurl") != package_url:
        raise ValueError("Feed must link to the exact stable ZIP")
    if any(t.text != "stable" for t in row.findall("tags/tag")):
        raise ValueError("Feed has non-stable tag")
    digest = row.findtext("sha256") or ""
    if not HEX.fullmatch(digest):
        raise ValueError("Missing or invalid ZIP checksum")
    if asset.get("digest") and asset["digest"] != "sha256:" + digest:
        raise ValueError("Published asset digest differs from XML")
    if hashlib.sha256(fetch(package_url, LIMIT_ZIP)).hexdigest() != digest:
        raise ValueError("Public ZIP bytes differ from feed checksum")
    return xml, version


def main():
    # Build all feeds before writing output; a failed check leaves Pages unchanged.
    products = [(name, *prepare(name, config)) for name, config in PRODUCTS.items()]
    OUT.mkdir(exist_ok=True)
    links = []
    for name, data, version in products:
        (OUT / name).write_bytes(data)
        links.append(f'<li><a href="{html.escape(name)}">{html.escape(name)}</a> — {html.escape(version)}</li>')
        print(name, version, hashlib.sha256(data).hexdigest())
    (OUT / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Jecko Development Update Server</title>'
        '<main><h1>Jecko Development Update Server</h1><p>Stable Joomla update feeds.</p><ul>'
        + "".join(links) + '</ul></main></html>\n', encoding="utf-8")
    (OUT / ".nojekyll").touch()


if __name__ == "__main__":
    main()
