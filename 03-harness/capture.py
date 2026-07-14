#!/usr/bin/env python3
"""
capture.py -- fetch every source in sources.json, validate it, and hash it.

Needs network. A 200 response is not proof of the right document: bot-walls answer 200
with a challenge page. So this validates the bytes (a .pdf must start %PDF-; an .html must
look like a page, not a Cloudflare interstitial) and quarantines anything that fails as
<path>.rejected rather than hashing an error page as though it were a source.

    python 03-harness/capture.py            # fetch only what is missing
    python 03-harness/capture.py --force    # re-fetch everything

Each captured file gets a sibling <file>.sha256 holding its SHA-256. verify.py re-hashes
against those sidecars offline; nothing downstream trusts a byte that was not hashed here.
"""
import argparse, hashlib, json, pathlib, sys, time, urllib.request, urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ap = argparse.ArgumentParser()
ap.add_argument("--force", action="store_true", help="re-fetch sources already captured")
ARGS = ap.parse_args()

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARCH = ROOT / "01-sources-archive"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

BOT_WALL_MARKERS = (b"Just a moment", b"Attention Required! | Cloudflare",
                    b"Enable JavaScript and cookies to continue", b"cf-browser-verification")

def sha256(b):
    return hashlib.sha256(b).hexdigest()

def looks_valid(kind, body):
    """Reject obvious bot-walls and wrong content types before hashing."""
    if any(m in body[:4096] for m in BOT_WALL_MARKERS):
        return False, "bot-challenge interstitial"
    if kind == "pdf":
        if not body.startswith(b"%PDF-"):
            return False, "not a PDF (no %PDF- magic)"
    elif kind == "html":
        head = body[:2048].lower()
        if b"<html" not in head and b"<!doctype html" not in head:
            return False, "not HTML (no <html> in head)"
    return True, ""

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def main():
    cfg = json.loads((ARCH / "sources.json").read_text(encoding="utf-8"))
    got = skipped = failed = 0
    for s in cfg["sources"]:
        dest = ARCH / s["path"]
        side = dest.with_suffix(dest.suffix + ".sha256")
        if dest.exists() and side.exists() and not ARGS.force:
            print(f"SKIP   {s['id']} (already captured)")
            skipped += 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            body = fetch(s["url"])
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            print(f"FAIL   {s['id']}  fetch error: {e}")
            failed += 1
            continue
        ok, why = looks_valid(s.get("type", ""), body)
        if not ok:
            (dest.with_suffix(dest.suffix + ".rejected")).write_bytes(body)
            print(f"REJECT {s['id']}  {why}  (kept as .rejected, not archived)")
            failed += 1
            continue
        dest.write_bytes(body)
        h = sha256(body)
        side.write_text(f"{h}  {dest.name}\n", encoding="utf-8")
        print(f"OK     {s['id']}  {len(body):>9,} bytes  {h[:16]}...")
        got += 1
        time.sleep(1)  # be polite between hosts
    print(f"\n{got} captured, {skipped} already present, {failed} failed/rejected.")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
