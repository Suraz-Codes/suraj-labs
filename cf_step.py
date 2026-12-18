#!/usr/bin/env python3
"""
cf_step.py - step-by-step Cloudflare Pages deploy (stdlib only, no wrangler).

Subcommands:
  create     create the Pages project
  probe      inspect the upload-token response shape
  upload     upload all assets + build manifest
  deploy     create the deployment from the manifest
  domain     attach custom domains
  dns        repoint www DNS
  status     read-only status of project + DNS
"""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

HERMES = os.environ.get("HERMES_HOME", r"C:\Users\L O Q\AppData\Local\hermes")
API = "https://api.cloudflare.com/client/v4"
PROJECT = "suraj-labs"
DOMAIN = "surajchaudhary.com.np"
HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
MANIFEST_PATH = os.path.join(HERE, ".cf_manifest.json")


def load_token():
    with open(os.path.join(HERMES, ".env"), encoding="utf-8") as f:
        for line in f:
            if line.startswith("CLOUDFLARE_PAGES_TOKEN="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


TOKEN = load_token()
AID = "fc2ca9a6713e08bf6fc3356703a0e6d1"
ZID = "79632c8a3ff162bce859dc3245f23498"


def api(path, method="GET", body=None, raw=None, headers=None, token=None):
    h = {"Authorization": "Bearer " + (token or TOKEN), "Content-Type": "application/json"}
    if headers:
        h.update(headers)
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)[:300]}]}
    except Exception as e:
        return {"success": False, "errors": [{"message": str(e)[:300]}]}


def multipart(fields, files):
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


CTYPES = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8", ".json": "application/json",
    ".xml": "application/xml", ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon",
}


def collect_files():
    """Return list of asset dicts.

    The manifest key MUST be the literal file path (e.g. "/tools/index.html").
    Pages resolves "/tools/index.html" -> "/tools/" itself. Rewriting the key
    to "/tools/" makes every directory route 404.
    """
    out = []
    for dp, dn, fn in os.walk(DIST):
        for f in fn:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, DIST).replace("\\", "/")
            url = "/" + rel
            ext = os.path.splitext(f)[1]
            with open(full, "rb") as fh:
                data = fh.read()
            out.append({
                "url": url, "rel": rel, "data": data,
                "ext": ext.lstrip(".").lower(),
                "ctype": CTYPES.get(ext.lower(), "application/octet-stream"),
            })
    return out


def asset_hash(data: bytes, extension: str) -> str:
    """32 lowercase hex chars, unique per (content, extension)."""
    payload = base64.b64encode(data) + extension.encode()
    return hashlib.blake2b(payload, digest_size=16).hexdigest()


# ------------------------------------------------------------------ steps
def cmd_create():
    r = api("/accounts/%s/pages/projects" % AID, method="POST", body={
        "name": PROJECT,
        "production_branch": "main",
        "build_config": {
            "build_command": "python3 build.py",
            "destination_dir": "dist",
            "root_dir": "",
        },
    })
    if r.get("success"):
        res = r.get("result") or {}
        print("CREATED project=%s url=%s subdomain=%s" % (
            res.get("name"), res.get("canonical_deployment", {}).get("url"),
            res.get("subdomain")))
        print("domains:", [d.get("name") for d in res.get("domains", [])])
        return 0
    errs = r.get("errors") or []
    txt = json.dumps(errs)
    if "already" in txt.lower():
        print("PROJECT_ALREADY_EXISTS")
        return 0
    print("FAILED: %s" % txt[:500])
    return 1


def cmd_probe():
    r = api("/accounts/%s/pages/projects/%s/upload-token" % (AID, PROJECT))
    print("success:", r.get("success"))
    print("keys:", list((r.get("result") or {}).keys()))
    res = r.get("result") or {}
    for k, v in res.items():
        sv = str(v)
        print("  %s = %s" % (k, sv[:120]))
    if not r.get("success"):
        print("errors:", json.dumps(r.get("errors"))[:300])
    return 0


def cmd_upload():
    r = api("/accounts/%s/pages/projects/%s/upload-token" % (AID, PROJECT))
    if not r.get("success"):
        print("UPLOAD_TOKEN_FAILED: %s" % json.dumps(r.get("errors"))[:300])
        return 1
    res = r.get("result") or {}
    jwt = res.get("token") or res.get("jwt") or res.get("value")
    if not jwt:
        print("no token in upload-token response: %s" % list(res.keys()))
        return 1
    print("got upload token (%d chars)" % len(jwt))

    files = collect_files()
    print("uploading %d files..." % len(files))
    manifest = {}
    assets = []
    for f in files:
        key = asset_hash(f["data"], f["ext"])
        manifest[f["url"]] = key
        assets.append({
            "key": key,
            "value": base64.b64encode(f["data"]).decode(),
            "base64": True,
            "metadata": {"contentType": f["ctype"]},
        })

    for i in range(0, len(assets), 18):
        chunk = assets[i:i + 18]
        up = api("/pages/assets/upload", method="POST", body=chunk, token=jwt)
        if not up.get("success"):
            print("UPLOAD_FAILED chunk %d: %s" % (i // 18, json.dumps(up.get("errors"))[:400]))
            return 1
        rres = up.get("result") or {}
        if rres.get("errors"):
            print("  chunk %d: %d asset errors: %s" % (
                i // 18, len(rres["errors"]), json.dumps(rres["errors"])[:200]))
    print("uploaded %d assets" % len(assets))

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    print("manifest saved: %d entries" % len(manifest))
    return 0


def cmd_deploy():
    if not os.path.exists(MANIFEST_PATH):
        print("no manifest - run upload first")
        return 1
    manifest = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    # keys MUST start with /
    manifest = {("/" + k.lstrip("/")): v for k, v in manifest.items()}
    # manifest must be a plain string field, NOT a file part (error 8000096)
    body, ctype = multipart(
        [("branch", "main"),
         ("commit_message", "Deploy via Hermes direct upload"),
         ("commit_hash", hashlib.sha1(str(os.path.getmtime(DIST)).encode()).hexdigest()[:40]),
         ("pages_build_output_dir", "dist"),
         ("manifest", json.dumps(manifest))],
        [])
    r = api("/accounts/%s/pages/projects/%s/deployments" % (AID, PROJECT),
            method="POST", raw=body, headers={"Content-Type": ctype})
    if not r.get("success"):
        print("DEPLOY_FAILED: %s" % json.dumps(r.get("errors"))[:600])
        return 1
    res = r.get("result") or {}
    print("deployment id : %s" % res.get("id"))
    print("deployment url: %s" % res.get("url"))
    print("stage         : %s" % (res.get("latest_stage") or {}).get("name"))
    return 0


def cmd_domain():
    for host in (DOMAIN, "www." + DOMAIN):
        r = api("/accounts/%s/pages/projects/%s/domains" % (AID, PROJECT),
                method="POST", body={"name": host})
        if r.get("success"):
            print("attached: %s" % host)
        else:
            txt = json.dumps(r.get("errors"))
            if "already" in txt.lower():
                print("already attached: %s" % host)
            else:
                print("FAILED %s: %s" % (host, txt[:300]))
    return 0


def cmd_dns():
    r = api("/zones/%s/dns_records?per_page=100" % ZID)
    recs = r.get("result") or []
    for rec in recs:
        print("  %-6s %-32s -> %s" % (rec.get("type"), rec.get("name"), rec.get("content")))
    www = [x for x in recs if x.get("name") == "www." + DOMAIN]
    if not www:
        print("\nno www record found")
        return 1
    target = "%s.pages.dev" % PROJECT
    up = api("/zones/%s/dns_records/%s" % (ZID, www[0]["id"]), method="PUT",
             body={"type": "CNAME", "name": "www." + DOMAIN, "content": target,
                   "ttl": 1, "proxied": True})
    if up.get("success"):
        print("\nwww -> %s (proxied)" % target)
    else:
        print("\nDNS_UPDATE_FAILED: %s" % json.dumps(up.get("errors"))[:300])
        return 1
    return 0


def _g(d, *path, default=""):
    """Safe nested get for API responses with null values."""
    cur = d
    for p in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(p)
        if cur is None:
            return default
    return cur


def cmd_status():
    r = api("/accounts/%s/pages/projects/%s" % (AID, PROJECT))
    if r.get("success"):
        p = r.get("result") or {}
        print("project   : %s" % _g(p, "name"))
        print("canonical : %s" % _g(p, "canonical_deployment", "url", default="(none yet)"))
        print("latest    : %s" % _g(p, "latest_deployment", "stage", default="(none yet)"))
        doms = _g(p, "domains", default=[]) or []
        names = [d.get("name") if isinstance(d, dict) else str(d) for d in doms]
        print("domains   : %s" % names)
        print("subdomain : %s" % _g(p, "subdomain"))
    else:
        print("no project yet (%s)" % json.dumps(r.get("errors"))[:150])
    print("\nDNS:")
    d = api("/zones/%s/dns_records?per_page=100" % ZID)
    for rec in (d.get("result") or []):
        print("  %-6s %-32s -> %s" % (rec.get("type"), rec.get("name"), rec.get("content")))
    return 0


CMDS = {"create": cmd_create, "probe": cmd_probe, "upload": cmd_upload,
        "deploy": cmd_deploy, "domain": cmd_domain, "dns": cmd_dns,
        "status": cmd_status}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print("usage: cf_step.py <%s>" % "|".join(CMDS))
        sys.exit(1)
    sys.exit(CMDS[sys.argv[1]]())
