#!/usr/bin/env python3
"""Keeps gf2e_global.json in step with the official game version and artwork.

Exits non-zero (failing the workflow) if a source is down or a URL is broken.
"""
import copy, hashlib, json, sys, tempfile, urllib.request, zipfile
from pathlib import Path

MANIFEST = Path(__file__).resolve().parent.parent / "gf2e_global.json"
CONFIG = "https://gf2-launcher-us.sunborngame.com/flexible_config"
WALLPAPERS = "https://gf2-web-us-api.sunborngame.com/website/img_list"
ICON = "https://gf2-us-cdn.sunborngame.com/prod/website/official_zf/pc/image/logo-200.png"
ZIP = "https://gf2-us-cdn.sunborngame.com/prod/package/PCClient/{}/GF2_Exilium_Origin.zip"


def request(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "manifest-check"})
    return urllib.request.urlopen(req, timeout=120)


def get_json(url):
    with request(url) as response:
        body = json.load(response)
    if body["code"] != 0:
        raise RuntimeError(f"{url} answered with code {body['code']}")
    return body["data"]


def head(url):
    with request(url, "HEAD") as response:
        return response.headers


def latest_version():
    plug = get_json(CONFIG)["flexible_config"]["nexon_plug"]
    return json.loads(plug)["game_client_version"]


def latest_background():
    return max(get_json(WALLPAPERS)["list"], key=lambda image: image["id"])["img_url"]


def current_icon():
    # The file name never changes, so the ETag goes in the URL to show new artwork.
    etag = head(ICON)["ETag"].strip('"')
    return f"{ICON}?v={etag}"


def describe_zip(url):
    md5 = hashlib.md5()
    with tempfile.TemporaryFile() as archive:
        with request(url) as response:
            while chunk := response.read(1 << 20):
                md5.update(chunk)
                archive.write(chunk)
        size = archive.tell()
        with zipfile.ZipFile(archive) as z:
            if "GF2_Exilium.exe" not in z.namelist():
                raise RuntimeError(f"GF2_Exilium.exe is not at the root of {url}")
            unpacked = sum(entry.file_size for entry in z.infolist())
    return {"file_url": url, "compressed_size": str(size), "decompressed_size": str(unpacked),
            "file_hash": md5.hexdigest().upper(), "file_path": "", "region_code": ""}


def update_version(manifest, version):
    known = next((v for v in manifest["game_versions"] if v["metadata"]["version"] == version), None)
    url = ZIP.format(version)
    if known:
        # Same version: only download again if the file behind the URL changed size.
        package = known["game"]["full"][0]
        if head(package["file_url"])["Content-Length"] != package["compressed_size"]:
            known["game"]["full"] = [describe_zip(package["file_url"])]
    else:
        known = copy.deepcopy(manifest["game_versions"][0])
        known["metadata"]["version"] = version
        known["metadata"]["versioned_name"] = f"Girls' Frontline 2: Exilium {version} (Global)"
        known["game"]["full"] = [describe_zip(url)]
        manifest["game_versions"].insert(0, known)
    manifest["latest_version"] = version
    return known


def main():
    old = MANIFEST.read_text(encoding="utf-8")
    manifest = json.loads(old)

    latest = update_version(manifest, latest_version())
    assets = {"game_icon": current_icon(), "game_background": latest_background(), "game_live_background": ""}
    for url in (assets["game_icon"], assets["game_background"]):
        if not head(url)["Content-Type"].startswith("image/"):
            raise RuntimeError(f"not an image: {url}")
    manifest["assets"] = assets
    latest["assets"] = dict(assets)

    new = json.dumps(manifest, indent=1, ensure_ascii=False)
    if new == old.rstrip("\n"):
        print("Nothing changed.")
        return
    MANIFEST.write_text(new, encoding="utf-8")
    print(f"Updated: version {manifest['latest_version']}, background {assets['game_background']}")


if __name__ == "__main__":
    sys.exit(main())
