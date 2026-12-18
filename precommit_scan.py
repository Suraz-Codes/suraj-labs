#!/usr/bin/env python3
"""
precommit_scan.py - fail loudly if a credential is about to be committed.

Checks both the staged file list and the staged diff content.
Run before every commit: python3 precommit_scan.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Filenames that must never be tracked
FORBIDDEN_FILES = [
    ".gh_token", ".gh_repo", ".gh_repo_id", ".cf_manifest.json", ".cf_source",
    ".env", ".git-credentials", "token.txt",
]

# Content patterns that indicate a leaked credential
CONTENT_PATTERNS = [
    (r"cfut_[A-Za-z0-9]{20,}", "Cloudflare API token"),
    (r"\bgh[pousr]_[A-Za-z0-9]{30,}", "GitHub token"),
    (r"\bgithub_pat_[A-Za-z0-9_]{50,}", "GitHub fine-grained PAT"),
    (r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{32,}", "OpenAI/Anthropic key"),
    (r"\bAIza[0-9A-Za-z\-_]{35}\b", "Google API key"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key"),
    (r"\bsk_live_[0-9a-zA-Z]{20,}", "Stripe live key"),
]


def git(*args):
    r = subprocess.run(["git"] + list(args), cwd=HERE, capture_output=True, text=True)
    return r.stdout or ""


def main():
    staged = [l.strip() for l in git("diff", "--cached", "--name-only").split("\n") if l.strip()]
    diff = git("diff", "--cached")

    problems = []

    for f in staged:
        base = os.path.basename(f)
        if base in FORBIDDEN_FILES or f in FORBIDDEN_FILES:
            problems.append("FILE WOULD BE COMMITTED: %s" % f)

    for pat, label in CONTENT_PATTERNS:
        for m in re.finditer(pat, diff):
            line_no = diff[:m.start()].count("\n") + 1
            problems.append("CREDENTIAL IN DIFF (%s) at diff line %d" % (label, line_no))

    # also check the full working tree versions of staged files
    for f in staged:
        p = os.path.join(HERE, f)
        if not os.path.isfile(p):
            continue
        try:
            body = open(p, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        for pat, label in CONTENT_PATTERNS:
            if re.search(pat, body):
                problems.append("CREDENTIAL IN FILE (%s): %s" % (label, f))

    if problems:
        print("BLOCKED - refusing to commit:")
        for p in problems:
            print("  - %s" % p)
        print()
        print("Unstage the offending files and add them to .gitignore.")
        return 1

    print("secret scan clean (%d staged files, %d bytes of diff)"
          % (len(staged), len(diff)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
