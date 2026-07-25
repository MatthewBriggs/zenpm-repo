#!/usr/bin/env python3
"""Regenerate manifest.json from packages/*.meta plus live GitHub release data.

Each packages/<id>.meta is a simple key=value file (same shape as the ZenLabs
repo uses, so an entry can be lifted straight into a PR there). Fields marked
"auto" below are filled in from the package's latest GitHub release, so a
release bump needs no manual edit here:

    version, size, published_at

Usage:  python3 update-manifest.py [--check]
        --check  exit non-zero if manifest.json is out of date (for CI)

Note ZenPM resolves the *latest GitHub release* itself when deciding whether an
update exists, so a stale `version` here does not break update detection — it
only affects what the catalogue listing displays before install.
"""

import argparse
import json
import os
import sys
import urllib.request

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
PACKAGES_DIR = os.path.join(REPO_ROOT, "packages")
MANIFEST = os.path.join(REPO_ROOT, "manifest.json")

REPO_INFO = {
    "id": "MattRepo",
    "name": "Matt's KOReader Repo",
    "url": "https://matthewbriggs.github.io/zenpm-repo/",
}

# ZenPM's manifest schema types these as JSON strings, not numbers. Emitting a
# number makes the Go backend fail to unmarshal the WHOLE manifest, and the
# repo silently appears empty — so they are coerced to str on the way out.
STRING_FIELDS = ("size", "stars", "version")

# Categories generate-manifest.sh in the ZenLabs repo accepts.
VALID_CATEGORIES = {"utility", "games", "productivity", "media", "theme",
                    "patches", "fonts"}

LIST_FIELDS = ("platforms", "dependencies", "conflicts",
               "incompatible_platforms")


def read_meta(path):
    meta = {}
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            meta[key.strip()] = value.strip()
    return meta


def github_release(source):
    """Return (tag, asset_size, published_at) for source's latest release."""
    if not source.startswith("https://github.com/"):
        return None, None, None
    slug = source[len("https://github.com/"):].strip("/")
    url = f"https://api.github.com/repos/{slug}/releases/latest"
    request = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json",
                      "User-Agent": "zenpm-repo-generator"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"token {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.load(response)
    except Exception as exc:                       # noqa: BLE001 - report and move on
        print(f"  warning: could not fetch release for {slug}: {exc}",
              file=sys.stderr)
        return None, None, None
    return data.get("tag_name"), data.get("assets", []), data.get("published_at")


def build_package(meta):
    category = meta.get("category", "")
    if category not in VALID_CATEGORIES:
        raise SystemExit(f"invalid category {category!r} for {meta.get('id')}")

    tag, assets, published = github_release(meta.get("source", ""))

    # Prefer the real release tag/asset size over whatever the .meta claims.
    if tag:
        meta["version"] = tag.lstrip("v")
    if published:
        meta["published_at"] = published
    wanted = meta.get("source_asset")
    for asset in assets or []:
        if asset.get("name") == wanted:
            meta["size"] = asset.get("size", 0)
            break

    package = {}
    for key, value in meta.items():
        if key in LIST_FIELDS:
            package[key] = [v.strip() for v in value.split(",") if v.strip()] \
                if isinstance(value, str) else value
        elif key in STRING_FIELDS:
            package[key] = str(value)
        else:
            package[key] = value
    package.setdefault("dependencies", [])
    return package


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true",
                        help="fail if manifest.json is stale")
    args = parser.parse_args()

    metas = sorted(f for f in os.listdir(PACKAGES_DIR) if f.endswith(".meta"))
    packages = []
    for name in metas:
        print(f"packaging {name}")
        packages.append(build_package(read_meta(os.path.join(PACKAGES_DIR, name))))

    manifest = {"schema_version": "1", "repo": REPO_INFO, "packages": packages}
    rendered = json.dumps(manifest, indent=2) + "\n"

    if args.check:
        current = open(MANIFEST).read() if os.path.exists(MANIFEST) else ""
        if current != rendered:
            print("manifest.json is out of date — run update-manifest.py",
                  file=sys.stderr)
            return 1
        print("manifest.json is up to date")
        return 0

    with open(MANIFEST, "w") as handle:
        handle.write(rendered)
    print(f"wrote {MANIFEST} ({len(packages)} package(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
