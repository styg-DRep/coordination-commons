#!/usr/bin/env python3
"""
Fetch a file the maintainer attached to an issue or comment, and nothing else.

    python3 _build/fetch_attachment.py <url> <out-path>

Used by the `archive` verb in place of a general download tool. Accepts only GitHub's own
attachment addresses (https://github.com/user-attachments/files/... , or the older
https://github.com/<owner>/<repo>/files/... for this repository), follows GitHub's redirect to its
storage, and refuses anything over 2 MB or anything that is not UTF-8 text. Prints the size and
sha256 so the pull request can name exactly what was archived.

Narrowing the host does not make the text trustworthy: an attachment can still carry words aimed
at the agent reading it. What keeps that harmless is what the agent may do afterwards (a branch,
a pull request, a comment) and the maintainer's review of the pull request.
"""

import hashlib
import os
import re
import sys
import urllib.request
from pathlib import Path

LIMIT = 2 * 1024 * 1024
REPO = os.environ.get("GITHUB_REPOSITORY", "styg-DRep/coordination-commons")
STORAGE = re.compile(r"^https://([a-z0-9-]+\.)*githubusercontent\.com/")


def allowed(url):
    if re.match(r"^https://github\.com/user-attachments/(files|assets)/[\w.-]+(/[^/?#]+)?$", url):
        return True
    return re.match(rf"^https://github\.com/{re.escape(REPO)}/files/\d+/[^/?#]+$", url, re.I) is not None


class OnlyGitHub(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not (allowed(newurl) or STORAGE.match(newurl)):
            raise SystemExit(f"Refused: the attachment redirected to {newurl}, which is not GitHub's storage.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if not allowed(url):
        raise SystemExit(f"Refused: {url} is not a GitHub attachment address. Attach the rationale to the issue "
                         f"as a file, or paste it.")
    opener = urllib.request.build_opener(OnlyGitHub)
    req = urllib.request.Request(url, headers={"User-Agent": "coordination-commons-archive"})
    with opener.open(req, timeout=30) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise SystemExit("Refused: the attachment is over 2 MB.")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise SystemExit("Refused: the attachment is not UTF-8 text.")
    return data


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = fetch(sys.argv[1])
    out = Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"Fetched {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}, to {out}.")


if __name__ == "__main__":
    main()
