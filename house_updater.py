#!/usr/bin/env python3
"""
AARPO Injection Fund - the house updater. House code, Python stdlib only.

The Captain's distribution law, implemented as written:
  - MICRO INSTALL: this small seed is all that travels first.
  - FROM THE HOUSE ONLY: every update piece is pulled from our own private
    repo (aarpotech1/aarpo-injection-fund) via the GitHub Git Data API,
    using the house token at ~/.ghdevice/token (read at runtime, never
    printed, never stored in this program).
  - 1 MB MICRO-TRANSFERS: pieces move in chunks of 1,000,000 bytes.
  - SLOWER ON PURPOSE: a deliberate pace between chunks.
  - VERIFIED AS IT LANDS: every chunk's SHA-256 is checked against the
    house manifest the moment it lands. A falsified chunk is refused and
    re-fetched once; a second failure aborts the layer - nothing installs.
  - BUILD, THEN PURGE: a layer is assembled in staging, the assembled
    whole is hash-verified, installed, and the staging is purged before
    the next layer. No construction mess is left on the machine.
  - A PEAK METER ON THE INSTALL: the install reads the transfer band
    itself - connect time (ping leg) and per-chunk receive timing -
    and shows its own green/yellow/red load bar as the chunks land.

Usage:  python3 house_updater.py [--pace SECONDS] [--layer NAME]
"""

import base64
import hashlib
import json
import os
import shutil
import socket
import sys
import tarfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "aarpotech1/aarpo-injection-fund"
API = "https://api.github.com"
TOKEN_PATH = os.path.expanduser("~/.ghdevice/token")
MANIFEST_PATH = "update/manifest.json"
DEFAULT_PACE = 0.6  # seconds between chunks - slower on purpose


def load_token():
    with open(TOKEN_PATH) as f:
        return f.read().strip()


def api_get(path, token, raw=False):
    req = urllib.request.Request(API + path, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AARPO-House-Updater/1.0",
    })
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    ms = (time.time() - t0) * 1000.0
    if raw:
        return body, ms
    return json.loads(body.decode("utf-8")), ms


def ping_leg():
    t0 = time.time()
    try:
        with socket.create_connection(("api.github.com", 443), timeout=10):
            return (time.time() - t0) * 1000.0
    except OSError:
        return None


def bar(frac, width=28):
    fill = int(round(frac * width))
    color = "\033[31m" if frac >= 0.85 else ("\033[33m" if frac >= 0.6 else "\033[32m")
    return f"{color}{'#' * fill}{'.' * (width - fill)}\033[0m"


def fetch_chunk(blob_sha, want_sha256, token):
    """Fetch one chunk by blob SHA; verify its SHA-256 as it lands.
    Returns (bytes, fetch_ms) or (None, fetch_ms) if verification fails."""
    data, ms = api_get(f"/repos/{REPO}/git/blobs/{blob_sha}", token)
    raw = base64.b64decode(data["content"])
    if hashlib.sha256(raw).hexdigest() != want_sha256:
        return None, ms
    return raw, ms


def install_layer(layer, token, pace):
    name = layer["name"]
    staging = os.path.join(HERE, "staging", name)
    shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging)
    print(f"\nLAYER {name}: {len(layer['chunks'])} chunk(s), "
          f"{layer['assembled_size']} bytes assembled")
    ping = ping_leg()
    print(f"  band ping leg (TCP connect, api.github.com): "
          f"{'%.1f ms' % ping if ping is not None else 'unreachable'}")
    best_rate = 0.0
    landed = 0
    assembled_path = os.path.join(staging, layer["assembled_name"])
    falsified = 0
    with open(assembled_path, "wb") as out:
        for i, ch in enumerate(layer["chunks"], 1):
            time.sleep(pace)  # slower on purpose
            raw, ms = fetch_chunk(ch["blob_sha"], ch["sha256"], token)
            if raw is None:
                falsified += 1
                print(f"  chunk {i}: HASH MISMATCH - refused, re-fetching once")
                raw, ms = fetch_chunk(ch["blob_sha"], ch["sha256"], token)
                if raw is None:
                    print(f"  chunk {i}: FAILED TWICE - layer aborted, "
                          f"nothing installed")
                    shutil.rmtree(staging, ignore_errors=True)
                    return False
            if len(raw) != ch["size"]:
                print(f"  chunk {i}: SIZE MISMATCH - layer aborted")
                shutil.rmtree(staging, ignore_errors=True)
                return False
            out.write(raw)
            landed += len(raw)
            rate = len(raw) / (ms / 1000.0) if ms > 0 else 0.0
            best_rate = max(best_rate, rate)
            frac = rate / best_rate if best_rate else 0
            print(f"  [{bar(frac)}] chunk {i}/{len(layer['chunks'])} landed "
                  f"{len(raw)} B in {ms:.0f} ms ({rate/1024:.0f} KiB/s) - "
                  f"install meter reads the band")
    digest = hashlib.sha256(open(assembled_path, "rb").read()).hexdigest()
    if digest != layer["assembled_sha256"]:
        print(f"  ASSEMBLED HASH MISMATCH - layer refused, nothing installed")
        shutil.rmtree(staging, ignore_errors=True)
        return False
    print(f"  assembled verified: sha256 {digest[:16]}... "
          f"({landed} payload bytes)")
    # install the layer
    kind = layer["install"]["kind"]
    if kind == "extract-binary":
        member = layer["install"]["member"]
        dest = os.path.join(HERE, layer["install"]["dest"])
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with tarfile.open(assembled_path, "r:gz") as tf:
            src = tf.extractfile(member)
            with open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
        os.chmod(dest, 0o755)
        print(f"  installed: {layer['install']['dest']} "
              f"({os.path.getsize(dest)} bytes)")
    else:
        print(f"  unknown install kind {kind} - layer held in staging")
        return False
    # BUILD DONE -> PURGE
    shutil.rmtree(staging, ignore_errors=True)
    print(f"  staging purged. falsified chunks refused: {falsified}")
    return True


def main():
    pace = DEFAULT_PACE
    only_layer = None
    args = sys.argv[1:]
    if "--pace" in args:
        pace = float(args[args.index("--pace") + 1])
    if "--layer" in args:
        only_layer = args[args.index("--layer") + 1]
    token = load_token()
    print("AARPO HOUSE UPDATER - pieces come from the house only")
    print(f"repo: {REPO}   pace: {pace}s between chunks (slower on purpose)")
    manifest, ms = api_get(f"/repos/{REPO}/contents/{MANIFEST_PATH}", token)
    manifest = json.loads(base64.b64decode(manifest["content"]).decode())
    print(f"manifest landed in {ms:.0f} ms: {len(manifest['layers'])} layer(s), "
          f"chunk size {manifest['chunk_size']} bytes")
    ok = True
    for layer in manifest["layers"]:
        if only_layer and layer["name"] != only_layer:
            continue
        ok = install_layer(layer, token, pace) and ok
    print("\nUPDATE COMPLETE" if ok else "\nUPDATE INCOMPLETE - see above")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
