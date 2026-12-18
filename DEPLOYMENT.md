# Deployment

The site is deployed to **Cloudflare Pages**.

| | |
|---|---|
| Project | `suraj-labs` |
| Pages URL | https://suraj-labs.pages.dev |
| Production URL | https://www.surajchaudhary.com.np |
| Build command | `python3 build.py` |
| Output directory | `dist` |

## How it is deployed

Two supported paths. Both produce the same `dist/` output.

### 1. Direct Upload via API (what the current setup uses)

```bash
python build.py
python cf_step.py upload     # uploads assets, builds the manifest
python cf_step.py deploy     # creates the deployment
```

Requires `CLOUDFLARE_PAGES_TOKEN` in the Hermes `.env` file with permissions:
Account > Cloudflare Pages (Edit), Account > Account Settings (Read),
Zone > DNS (Edit), Zone > Zone (Read).

Useful subcommands:

```bash
python cf_step.py status     # project state + current DNS records
python cf_step.py domain     # attach the custom domains
python cf_step.py dns        # repoint apex/www at the Pages project
```

**Important:** the manifest key must be the literal file path (`/tools/index.html`),
not a directory path (`/tools/`). Pages resolves directory indexes itself. Rewriting
the key to a directory path makes every nested route return 404.

The `manifest` field must be sent as a plain text field in the multipart body,
not as a file part - a file part fails with error `8000096`.

### 2. Git integration (auto-deploy)

Connect the GitHub repository to the Pages project and Cloudflare rebuilds on
every push to `main`. Set the build command to `python3 build.py` and the output
directory to `dist`.

## DNS

Both records are CNAMEs to the Pages project, proxied through Cloudflare:

```
surajchaudhary.com.np      CNAME  suraj-labs.pages.dev
www.surajchaudhary.com.np  CNAME  suraj-labs.pages.dev
```

A zone redirect rule sends the apex to `www`, so the canonical URL is always
`https://www.surajchaudhary.com.np`. The redirect rule is intentionally left in
place - it provides the single canonical host that Google expects.

## Verifying a deployment

```bash
python live_check2.py         # JSON-LD, canonical, h1, assets, SEO checks
python validate.py             # local structural validation
python perf.py                # page weight and request count
```

`live_check2.py` exits with a list of problems and prints `ALL CHECKS PASSED`
when the live site is healthy.

## Rolling back

Every deployment is retained in the Pages dashboard. Redeploy an earlier one
from the Deployments tab, or re-upload a previous `dist/` folder.

## Blogger

The old Blogger site is still reachable at the blogspot URL and serves as a
fallback. It is no longer attached to the custom domain.
