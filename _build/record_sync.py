#!/usr/bin/env python3
"""
Fill the Record (content/log/record.yml) from the chain.

    python3 _build/record_sync.py              # query Koios and update record.yml
    python3 _build/record_sync.py --dry-run    # report what would change, write nothing

Runs in GitHub Actions (record-sync.yml), which has network access; the result arrives as a
pull request for the maintainer to review. It can also be run anywhere Koios is reachable.

What it writes, and what it never touches:

  Chain fields (written and refreshed by this script): act, credential, action, title,
  action_type, date, tx, token, anchor, outcome.

  Maintainer fields (never written or changed by this script): framework, note, rationale,
  postures, moments. A new row arrives with these empty; filling them is the maintainer's call.

Invariant 9 (CLAUDE.md): record what the chain shows. If Koios does not return a field, it is
left empty rather than guessed. If Koios's response does not have the shape this script expects,
it stops with an error and writes nothing.

Rows written by hand:

  - Acts Koios does not index (CIP-179 survey responses, Ekklesia votes) are added by hand; this
    script leaves them exactly as they are.
  - A row with an `action` (a GAID) but no `tx` is waiting to be matched: the next sync fills its
    chain fields from this DRep's vote on that action, and keeps its id. If the DRep voted more
    than once on the action, the latest vote claims the row and earlier votes get rows of their
    own. If the chain shows no vote, the row stays unmatched and `act` stays empty.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / "content" / "log" / "record.yml"
SITE = ROOT / "site" / "site.yml"
KOIOS = "https://api.koios.rest/api/v1"
PAGE = 500

CHAIN_FIELDS = ("act", "credential", "action", "title", "action_type", "date", "tx", "token",
                "anchor", "outcome")
MAINTAINER_FIELDS = ("framework", "note", "rationale", "postures", "moments")
HEADER = """\
# The Record: every act signed on chain with this DRep's credentials.
#
# Chain fields (act … outcome) are filled and refreshed by _build/record_sync.py from Koios.
# Maintainer fields (framework, note, rationale, postures, moments) are yours; the sync never
# changes them. Acts Koios does not index (CIP-179 surveys, Ekklesia votes) are added by hand,
# with act: survey or act: ekklesia and an id of your choosing.
#
# Row ids are permanent: other pages link to record/#<id>. Never change or reuse one.
"""


class SyncError(Exception):
    pass


def get(path, params):
    url = f"{KOIOS}/{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                       "User-Agent": "coordination-commons-record-sync"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            if not isinstance(data, list):
                raise SyncError(f"Koios /{path} returned {type(data).__name__}, expected a list.")
            return data
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise SyncError(f"Koios /{path} answered HTTP {e.code}.") from None
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise SyncError(f"Could not reach Koios ({e.reason}).") from None


def get_all(path, params):
    rows, offset = [], 0
    while True:
        page = get(path, {**params, "offset": offset, "limit": PAGE})
        rows.extend(page)
        if len(page) < PAGE:
            return rows
        offset += PAGE


def need(row, keys, what):
    missing = [k for k in keys if k not in row]
    if missing:
        raise SyncError(f"{what}: Koios row is missing {', '.join(missing)}. The API may have changed; "
                        f"nothing was written.")


def day(ts):
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime("%Y-%m-%d") if ts else None


def token(v):
    return {"yes": "YES", "no": "NO", "abstain": "ABSTAIN"}.get(str(v).lower())


def proposal_info(proposal_id, cache):
    if proposal_id in cache:
        return cache[proposal_id]
    rows = get("proposal_list", {"proposal_id": f"eq.{proposal_id}"})
    info = {"title": None, "action_type": None, "outcome": None}
    if rows:
        p = rows[0]
        meta = p.get("meta_json") or {}
        body = meta.get("body") if isinstance(meta, dict) else None
        if isinstance(body, dict) and isinstance(body.get("title"), str):
            info["title"] = body["title"].strip()
        info["action_type"] = p.get("proposal_type")
        for field, outcome in (("enacted_epoch", "enacted"), ("ratified_epoch", "ratified"),
                               ("dropped_epoch", "dropped"), ("expired_epoch", "expired")):
            if p.get(field) is not None:
                info["outcome"] = outcome
                break
        else:
            info["outcome"] = "live"
    cache[proposal_id] = info
    return info


def chain_rows(credentials):
    cache, rows = {}, []
    for cred in credentials:
        for v in get_all("drep_votes", {"_drep_id": cred}):
            need(v, ("proposal_id", "vote_tx_hash", "block_time", "vote"), "drep_votes")
            info = proposal_info(v["proposal_id"], cache)
            rows.append({
                "act": "vote", "credential": cred, "action": v["proposal_id"],
                "title": info["title"], "action_type": info["action_type"],
                "date": day(v["block_time"]), "tx": v["vote_tx_hash"], "token": token(v["vote"]),
                "anchor": v.get("meta_url"), "outcome": info["outcome"],
            })
        for u in get_all("drep_updates", {"_drep_id": cred}):
            need(u, ("update_tx_hash", "block_time", "action"), "drep_updates")
            act = {"registered": "registration", "updated": "update",
                   "deregistered": "deregistration"}.get(str(u["action"]).lower(), str(u["action"]).lower())
            rows.append({
                "act": act, "credential": cred, "action": None, "title": None, "action_type": None,
                "date": day(u["block_time"]), "tx": u["update_tx_hash"], "token": None,
                "anchor": u.get("meta_url"), "outcome": None,
            })
    return rows


def new_id(row, taken):
    prefix = {"vote": "vote", "registration": "reg", "update": "upd", "deregistration": "dereg"}.get(row["act"], "act")
    base = f"{prefix}-{row['tx'][:10]}"
    rid, n = base, 2
    while rid in taken:
        rid, n = f"{base}-{n}", n + 1
    return rid


def merge(existing, fresh):
    """Refresh chain fields on rows already in the Record, append new ones. Returns (rows, added, changed)."""
    by_key = {(r.get("credential"), r.get("tx")): r for r in existing if r.get("tx")}
    waiting = {r["action"]: r for r in existing if r.get("action") and not r.get("tx")}
    taken = {r["id"] for r in existing if r.get("id")}
    added, changed = [], []
    # Latest first, so that when an action was voted on more than once the latest vote claims
    # a waiting row.
    for f in sorted(fresh, key=lambda f: f["date"] or "", reverse=True):
        key = (f["credential"], f["tx"])
        if key not in by_key and f["act"] == "vote" and f["action"] in waiting:
            row = waiting.pop(f["action"])
            diff = {k: (row.get(k), f[k]) for k in CHAIN_FIELDS if row.get(k) != f[k] and f[k] is not None}
            row.update({k: new for k, (_, new) in diff.items()})
            by_key[key] = row
            changed.append((row.get("id"), diff))
        elif key in by_key:
            row = by_key[key]
            diff = {k: (row.get(k), f[k]) for k in CHAIN_FIELDS if row.get(k) != f[k] and f[k] is not None}
            if diff:
                row.update({k: new for k, (_, new) in diff.items()})
                changed.append((row["id"], diff))
        else:
            row = {"id": new_id(f, taken), **f, **{k: None for k in MAINTAINER_FIELDS}}
            row["postures"], row["moments"] = [], []
            taken.add(row["id"])
            existing.append(row)
            by_key[key] = row
            added.append(row["id"])
    existing.sort(key=lambda r: (r.get("date") or "", r.get("id") or ""), reverse=True)
    return existing, added, changed


def load_record():
    if not RECORD.exists():
        return []
    data = yaml.safe_load(RECORD.read_text(encoding="utf-8")) or []
    if not isinstance(data, list):
        raise SyncError("content/log/record.yml must be a list of rows.")
    return data


def write_record(rows):
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(HEADER + "\n" + yaml.safe_dump(rows, sort_keys=False, allow_unicode=True, width=100),
                      encoding="utf-8")


def main():
    site = yaml.safe_load(SITE.read_text(encoding="utf-8"))
    credentials = [c["id"] for c in site.get("credentials", [])] or [site["drep_id"]]
    try:
        rows, added, changed = merge(load_record(), chain_rows(credentials))
    except SyncError as e:
        sys.exit(f"error:   {e}")
    print(f"{len(added)} new act(s), {len(changed)} row(s) refreshed, {len(rows)} in the Record.")
    for rid in added:
        print(f"  + {rid}")
    for rid, diff in changed:
        print(f"  ~ {rid}: " + ", ".join(f"{k} {old!r} → {new!r}" for k, (old, new) in diff.items()))
    if "--dry-run" not in sys.argv and (added or changed):
        write_record(rows)


if __name__ == "__main__":
    main()
