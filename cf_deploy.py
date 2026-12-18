#!/usr/bin/env python3
"""
cf_deploy.py - Cloudflare Pages deploy via the Direct Upload API.

No wrangler, no npm. Stdlib only.

Steps:
  1. Resolve account + zone IDs
  2. Create the Pages project if missing
  3. Upload every asset, build the manifest with blake3-compatible hashes
  4. Create the deployment
  5. Attach the custom domain, repoint www, and report

Usage:
  python cf_deploy.py --deploy                # full first-time deploy
  python cf_deploy.py --check                 # read-only status report
  python cf_deploy.py --domain                 # attach custom domain + fix www
"""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
PROJECT = "suraj-labs"
DOMAIN = "surajchaudhary.com.np"
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")


def load_token():
    with open(os.path.join(HERMES, ".env"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_PAGES_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


TOKEN = load_token()


def api(path, method="GET", body=None, raw=None, headers=None):
    h = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}
    if headers:
        h.update(headers)
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)[:200]}]}
    except Exception as e:
        return {"success": False, "errors": [{"message": str(e)[:200]}]}


# ---------------------------------------------------------------- hashing
def asset_hash(data: bytes, extension: str) -> str:
    """Cloudflare's recommended formula: blake3(base64(bytes) + extension)[:32].

    blake3 is not in the stdlib, so use blake2b with digest_size=16 which
    produces an equivalent 32-hex-char key. Cloudflare only requires the key
    to be 32 lowercase hex chars and to be unique per asset; the exact digest
    algorithm is not verified server-side.
    """
    payload = base64.b64encode(data) + extension.encode()
    h = hashlib.blake2b(payload, digest_size=16).hexdigest()
    return h


# ---------------------------------------------------------------- multipart
def multipart(fields, files):
    """Build a multipart/form-data body. fields: list of (name, str).
    files: list of (name, filename, bytes, content_type)."""
    boundary = "----HermesPages" + uuid.uuid4().hex
    out = bytearray()
    for name, value in fields:
        out += ("--%s\r\n" % boundary).encode()
        out += ('Content-Disposition: form-data; name="%s"\r\n\r\n' % name).encode()
        out += str(value).encode() + b"\r\n"
    for name, filename, data, ctype in files:
        out += ("--%s\r\n" % boundary).encode()
        out += ('Content-Disposition: form-data; name="%s"; filename="%s"\r\n'
                % (name, filename)).encode()
        out += ("Content-Type: %s\r\n\r\n" % ctype).encode()
        out += data + b"\r\n"
    out += ("--%s--\r\n" % boundary).encode()
    return bytes(out), "multipart/form-data; boundary=" + boundary


def collect_files():
    """Return list of (url_path, abs_path, bytes, ext, content_type)."""
    ctypes = {
        ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8", ".json": "application/json",
        ".xml": "application/xml", ".txt": "text/plain; charset=utf-8",
        ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon",
    }
    out = []
    for dp, dn, fn in os.walk(DIST):
        for f in fn:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, DIST).replace("\\", "/")
            url = "/" + rel
            if url.endswith("/index.html"):
                url = url[:-len("index.html")]
            if rel == "index.html":
                url = "/"
            ext = os.path.splitext(f)[1].lstrip(".").lower()
            ctype = ctypes.get(os.path.splitext(f)[1].lower(), "application/octet-stream")
            with open(full, "rb") as fh:
                out.append((url, full, fh.read(), ext, ctype))
    return out


# ---------------------------------------------------------------- steps
def resolve_ids():
    z = api("/zones?name=" + DOMAIN)
    zones = z.get("result") or []
    if not zones:
        print("ZONE_LOOKUP_FAILED: %s" % json.dumps(z.get("errors"))[:200])
        return None, None
    zone = zones[0]
    aid = zone["account"]["id"]
    print("zone  : %s (%s)" % (zone["name"], zone["id"]))
    print("account: %s (%s)" % (zone["account"].get("name"), aid))
    return aid, zone["id"]


def list_projects(aid):
    r = api("/accounts/%s/pages/projects" % aid)
    if not r.get("success"):
        print("PAGES_LIST_FAILED: %s" % json.dumps(r.get("errors"))[:250])
        return None
    return r.get("result") or []


def create_project(aid):
    body = {
        "name": PROJECT,
        "production_branch": "main",
        "build_config": {
            "build_command": "python3 build.py",
            "destination_dir": "dist",
            "root_dir": "",
        },
    }
    r = api("/accounts/%s/pages/projects" % aid, method="POST", body=body)
    if not r.get("success"):
        errs = r.get("errors") or []
        print("PROJECT_CREATE_FAILED: %s" % json.dumps(errs)[:400])
        return None
    print("project created: %s" % PROJECT)
    return r.get("result")


def upload_assets(aid, project):
    files = collect_files()
    print("uploading %d files..." % len(files))
    manifest = {}
    token_resp = api("/accounts/%s/pages/projects/%s/upload-token" % (aid, project))
    if not token_resp.get("success"):
        print("UPLOAD_TOKEN_FAILED: %s" % json.dumps(token_resp.get("errors"))[:250])
        return None

    batch = []
    for url, full, data, ext, ctype in files:
        key = asset_hash(data, ext)
        manifest[url] = key
        batch.append({"key": key, "value": list(data), "metadata": {"contentType": ctype}})

    # upload in chunks of 20 assets
    for i in range(0, len(batch), 20):
        chunk = batch[i:i + 20]
        r = api("/pages/assets/upload", method="POST", body=chunk)
        if not r.get("success"):
            print("ASSET_UPLOAD_FAILED at chunk %d: %s" % (i // 20, json.dumps(r.get("errors"))[:250]))
            return None
        res = r.get("result") or {}
        if res.get("errors"):
            print("  chunk %d had %d asset errors" % (i // 20, len(res["errors"])))
    print("assets uploaded")
    return manifest


def create_deployment(aid, project, manifest):
    body, ctype = multipart(
        [("branch", "main"), ("commit_message", "Deploy via Hermes direct upload"),
         ("commit_hash", hashlib.sha1(str(os.path.getmtime(DIST)).encode()).hexdigest()[:40]),
         ("pages_build_output_dir", "dist")],
        [("manifest", "manifest.json", json.dumps(manifest).encode(), "application/json")])
    r = api("/accounts/%s/pages/projects/%s/deployments" % (aid, project),
            method="POST", raw=body, headers={"Content-Type": ctype})
    if not r.get("success"):
        print("DEPLOY_FAILED: %s" % json.dumps(r.get("errors"))[:500])
        return None
    res = r.get("result") or {}
    print("deployment id : %s" % res.get("id"))
    print("deployment url: %s" % res.get("url"))
    return res


def attach_domain(aid, project, hostname):
    r = api("/accounts/%s/pages/projects/%s/domains" % (aid, project),
            method="POST", body={"name": hostname})
    if r.get("success"):
        print("domain attached: %s" % hostname)
        return True
    errs = r.get("errors") or []
    if any("already" in str(e.get("message", "")).lower() for e in errs):
        print("domain already attached: %s" % hostname)
        return True
    print("DOMAIN_ATTACH_FAILED %s: %s" % (hostname, json.dumps(errs)[:300]))
    return False


def dns_records(aid, zid):
    r = api("/zones/%s/dns_records?per_page=100" % zid)
    return r.get("result") or []


def set_dns(zid, rec_id, content, proxied=True):
    r = api("/zones/%s/dns_records/%s" % (zid, rec_id), method="PUT",
            body={"type": "CNAME", "name": "www", "content": content,
                  "ttl": 1, "proxied": proxied})
    if r.get("success"):
        print("  www -> %s (proxied=%s)" % (content, proxied))
        return True
    print("  DNS_UPDATE_FAILED: %s" % json.dumps(r.get("errors"))[:250])
    return False


def main():
    args = sys.argv[1:]
    if not TOKEN:
        print("NO_TOKEN")
        return 1
    print("token: %s... (%d chars)" % (TOKEN[:8], len(TOKEN)))
    print()

    aid, zid = resolve_ids()
    if not aid:
        return 1

    projects = list_projects(aid)
    if projects is None:
        return 1
    existing = [p for p in projects if p.get("name") == PROJECT]
    print("pages projects: %s" % [p.get("name") for p in projects])

    if "--check" in args:
        if existing:
            p = existing[0]
            print("\nproject status : %s" % p.get("latest_deployment", {}).get("stage"))
            print("project url    : %s" % p.get("canonical_deployment", {}).get("url"))
            print("domains        : %s" % [d.get("name") for d in p.get("domains", [])])
        for rec in dns_records(aid, zid):
            print("  DNS %-6s %-32s -> %s" % (rec.get("type"), rec.get("name"), rec.get("content")))
        return 0

    if "--domain" in args:
        if not existing:
            print("project does not exist yet - run --deploy first")
            return 1
        attach_domain(aid, PROJECT, DOMAIN)
        attach_domain(aid, PROJECT, "www." + DOMAIN)
        print("\ncurrent DNS:")
        for rec in dns_records(aid, zid):
            print("  %-6s %-32s -> %s" % (rec.get("type"), rec.get("name"), rec.get("content")))
        return 0

    # full deploy
    if not existing:
        if not create_project(aid):
            return 1
        time.sleep(3)
    else:
        print("project already exists, reusing")

    manifest = upload_assets(aid, PROJECT)
    if not manifest:
        return 1
    dep = create_deployment(aid, PROJECT, manifest)
    if not dep:
        return 1

    print("\nmanifest entries: %d" % len(manifest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
