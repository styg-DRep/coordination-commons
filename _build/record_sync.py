#!/usr/bin/env python3
"""
Fill the Record (content/log/record.yml) from the chain.

    python3 _build/record_sync.py              # query Koios and update record.yml
    python3 _build/record_sync.py --dry-run    # report what would change, write nothing

Runs in GitHub Actions (record-sync.yml), which has network access; the result arrives as a
pull request for the maintainer to review. It can also be run anywhere Koios is reachable.

What it writes, and what it never touches:

  Chain fields (written and refreshed by this script): act, credential, action, title,
  action_type, proposed, date, tx, token, anchor, outcome. `date` is the day of the act;
  `proposed` is the day the action itself was submitted.

  Maintainer fields (never written or changed by this script): framework, note, rationale,
  postures, moments. A new row arrives with these empty; filling them is the maintainer's call.

Invariant 9 (CLAUDE.md): record what the chain shows. If Koios does not return a field, it is
left empty rather than guessed. If Koios's response does not have the shape this script expects,
it stops with an error and writes nothing.

One row per act. A vote is identified by (credential, tx, action): a single transaction can carry
votes on several actions, and each is its own row. A refresh never changes a row's credential, tx
or action. Before writing, the result is checked (record_problems below, which Validate also runs):
ids are unique, no act appears twice, and every row that links a rationale carries the action that
rationale was written for. If a check fails, nothing is written.

An `anchor` of null means the vote carried no anchor on chain: Koios returns the field on every
vote, and a vote row without it stops the sync.

Rows written by hand:

  - Acts Koios does not index (CIP-179 survey responses, Ekklesia votes) are added by hand; this
    script leaves them exactly as they are.
  - A row with an `action` (a GAID) but no `tx` is waiting to be matched: the next sync fills its
    chain fields from this DRep's vote on that action, and keeps its id. If the DRep voted more
    than once on the action, the latest vote claims the row and earlier votes get rows of their
    own. If the chain shows no vote, the row stays unmatched: `act`, `tx`, `date` and `token` stay
    empty, and only what the chain says about the action (title, action_type, proposed, outcome)
    is filled, with `checked`: the day the sync first read the chain and found no act. `checked` is
    written only by a run that read every credential in site/site.yml in full (all pages of
    drep_votes and drep_updates); any failed or malformed query stops the run before anything is
    written. It establishes what Koios returned, no more: a vote Koios has not indexed would be
    missed. Until a row has `checked`, the site says it has not been read yet, not that no vote
    was cast. That is how
    a rationale written without a vote appears in the Record.
"""

import json
import re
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
TODAY = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d")

IDENTITY_FIELDS = ("credential", "tx", "action")
CHAIN_FIELDS = ("act", "credential", "action", "title", "action_type", "proposed", "date", "tx",
                "token", "anchor", "outcome")
ACTION_FIELDS = ("title", "action_type", "proposed", "outcome")   # facts about the action, not the act
# What each outcome means comes from outside this repository:
#   CIP-1694 (https://cips.cardano.org/cip/CIP-1694): Info actions cannot be ratified or enacted;
#     an action not ratified by its deadline has expired.
#   db-sync schema (https://github.com/IntersectMBO/cardano-db-sync/blob/master/doc/schema.md,
#     gov_action_proposal.dropped_epoch): dropped on expiry, on enactment, or when a dependency expires.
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
    info = {"title": None, "action_type": None, "proposed": None, "outcome": None}
    if rows:
        p = rows[0]
        meta = p.get("meta_json") or {}
        body = meta.get("body") if isinstance(meta, dict) else None
        if isinstance(body, dict) and isinstance(body.get("title"), str):
            info["title"] = body["title"].strip()
        info["action_type"] = p.get("proposal_type")
        info["proposed"] = day(p.get("block_time"))
        # Order matters. db-sync sets dropped_epoch whenever a proposal leaves the ledger state:
        # on expiry, on enactment, or when an action it depends on expires. So expired is read
        # before dropped, and "dropped" is left for the last case alone. The ledger never ratifies
        # an Info action, so Info actions end as "expired" whatever their tally.
        for field, outcome in (("enacted_epoch", "enacted"), ("ratified_epoch", "ratified"),
                               ("expired_epoch", "expired"), ("dropped_epoch", "dropped")):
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
            need(v, ("proposal_id", "vote_tx_hash", "block_time", "vote", "meta_url"), "drep_votes")
            info = proposal_info(v["proposal_id"], cache)
            rows.append({
                "act": "vote", "credential": cred, "action": v["proposal_id"],
                "title": info["title"], "action_type": info["action_type"],
                "proposed": info["proposed"], "date": day(v["block_time"]), "tx": v["vote_tx_hash"], "token": token(v["vote"]),
                "anchor": v.get("meta_url"), "outcome": info["outcome"],
            })
        for u in get_all("drep_updates", {"_drep_id": cred}):
            need(u, ("update_tx_hash", "block_time", "action"), "drep_updates")
            act = {"registered": "registration", "updated": "update",
                   "deregistered": "deregistration"}.get(str(u["action"]).lower(), str(u["action"]).lower())
            rows.append({
                "act": act, "credential": cred, "action": None, "title": None, "action_type": None,
                "proposed": None, "date": day(u["block_time"]), "tx": u["update_tx_hash"], "token": None,
                "anchor": u.get("meta_url"), "outcome": None,
            })
    return rows, cache


def refresh_unvoted(rows, cache):
    """Fill what the chain says about the action on rows that wait for a vote that never came."""
    changed = []
    for row in rows:
        if row.get("action") and not row.get("tx"):
            info = proposal_info(row["action"], cache)
            diff = {k: (row.get(k), info[k]) for k in ACTION_FIELDS
                    if info[k] is not None and row.get(k) != info[k]}
            if not row.get("checked"):
                diff["checked"] = (None, TODAY())
            if diff:
                row.update({k: new for k, (_, new) in diff.items()})
                changed.append((row.get("id"), diff))
    return changed


def key_of(row):
    return tuple(row.get(k) for k in IDENTITY_FIELDS)


def new_id(row, taken):
    """vote-<tx>-<action>: the tx prefix, then the action's last six characters, so that votes
    sharing a transaction get distinct, stable ids that do not depend on the order Koios returns."""
    prefix = {"vote": "vote", "registration": "reg", "update": "upd", "deregistration": "dereg"}.get(row["act"], "act")
    base = f"{prefix}-{row['tx'][:10]}"
    if row.get("action"):
        base += f"-{row['action'][-6:]}"
    rid, n = base, 2
    while rid in taken:
        rid, n = f"{base}-{n}", n + 1
    return rid


def sort_key(row):
    """Newest first by the day of the act, or for a row with no act the day the action was proposed."""
    return (str(row.get("date") or row.get("proposed") or ""), row.get("id") or "")


def merge(existing, fresh):
    """Refresh chain fields on rows already in the Record, append new ones. Returns (rows, added, changed)."""
    by_key = {key_of(r): r for r in existing if r.get("tx")}
    waiting = {r["action"]: r for r in existing if r.get("action") and not r.get("tx")}
    taken = {r["id"] for r in existing if r.get("id")}
    added, changed = [], []

    def refresh(row, f):
        return {k: (row.get(k), f[k]) for k in CHAIN_FIELDS
                if k not in IDENTITY_FIELDS and row.get(k) != f[k] and f[k] is not None}

    # Latest first, so that when an action was voted on more than once the latest vote claims a
    # waiting row; then by tx and action, so that ids are assigned in the same order every run.
    for f in sorted(fresh, key=lambda f: (f["date"] or "", f["tx"], f["action"] or ""), reverse=True):
        key = key_of(f)
        if key in by_key:
            row = by_key[key]
            diff = refresh(row, f)
            if diff:
                row.update({k: new for k, (_, new) in diff.items()})
                changed.append((row["id"], diff))
        elif f["act"] == "vote" and f["action"] in waiting:
            row = waiting.pop(f["action"])
            row.pop("checked", None)            # a vote has now been read; the no-act check no longer applies
            diff = {k: (row.get(k), f[k]) for k in CHAIN_FIELDS if row.get(k) != f[k] and f[k] is not None}
            row.update({k: new for k, (_, new) in diff.items()})
            by_key[key] = row
            changed.append((row.get("id"), diff))
        else:
            row = {"id": new_id(f, taken), **f, **{k: None for k in MAINTAINER_FIELDS}}
            row["postures"], row["moments"] = [], []
            taken.add(row["id"])
            existing.append(row)
            by_key[key] = row
            added.append(row["id"])
    existing.sort(key=sort_key, reverse=True)
    return existing, added, changed


DECLARED_GAID = re.compile(
    r"^\s*(?:\|\s*GAID\s*\||(?:gaid|action):)\s*['\"]?(gov\\?_action1[0-9a-z]{50,})", re.M)


def rationale_gaid(slug):
    """The GAID an archived rationale declares itself to be about: its `| GAID |` table row, or a
    `gaid:` / `action:` field in its frontmatter. Returns "" if the rationale declares none, and
    None if it does not exist. Other GAIDs it mentions (a companion action, say) do not count."""
    path = ROOT / "content" / "archive" / "rationales" / slug / "rationale.md"
    if not path.exists():
        return None
    found = {g.replace("\\_", "_") for g in DECLARED_GAID.findall(path.read_text(encoding="utf-8"))}
    return found.pop() if len(found) == 1 else ""


def record_problems(rows):
    """Consistency checks on the Record. Returns a list of plain-language problems."""
    problems, ids, keys, linked = [], {}, {}, set()
    for i, r in enumerate(rows):
        rid = r.get("id")
        where = f'Record row "{rid}"' if rid else f"Record row {i + 1}"
        if not rid:
            problems.append(f"{where} has no id. Give it one: lowercase words and hyphens.")
        elif rid in ids:
            problems.append(f'Record id "{rid}" is used twice. Ids are permanent; give the newer row a new one.')
        ids[rid] = r
        if r.get("tx"):
            k = key_of(r)
            if k in keys:
                problems.append(f'{where} and Record row "{keys[k]}" are the same act '
                                f"(credential, tx and action all match).")
            keys[k] = rid
        slug = r.get("rationale")
        if slug:
            linked.add(slug)
            gaid = rationale_gaid(slug)
            if gaid is None:
                problems.append(f'{where} links rationale "{slug}", which is not in content/archive/rationales/.')
            elif not gaid:
                problems.append(f'Archived rationale "{slug}" does not declare one GAID (a "| GAID |" table '
                                f'row or a gaid: field), so its Record row cannot be checked.')
            elif r.get("action") != gaid:
                problems.append(f'{where} links rationale "{slug}", which is about {gaid}, but the row '
                                f'records action {r.get("action")}. They must be the same action.')
    archive = ROOT / "content" / "archive" / "rationales"
    for d in sorted(p.name for p in archive.iterdir() if (p / "rationale.md").exists()):
        if d not in linked:
            problems.append(f'Archived rationale "{d}" has no Record row. Add a row with rationale: {d}.')
    return problems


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


def lock_ids(rows):
    """Append each row id not yet in site/anchors.lock, so Validate warns if a cited row disappears."""
    lock = ROOT / "site" / "anchors.lock"
    have = set(lock.read_text(encoding="utf-8").splitlines()) if lock.exists() else set()
    new = [f"record/#{r['id']}" for r in rows if r.get("id") and f"record/#{r['id']}" not in have]
    if new:
        with lock.open("a", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in new))


def main():
    site = yaml.safe_load(SITE.read_text(encoding="utf-8"))
    credentials = [c["id"] for c in site.get("credentials", [])] or [site["drep_id"]]
    try:
        fresh, cache = chain_rows(credentials)
        rows, added, changed = merge(load_record(), fresh)
        changed += refresh_unvoted(rows, cache)
        rows.sort(key=sort_key, reverse=True)
    except SyncError as e:
        sys.exit(f"error:   {e}")
    problems = record_problems(rows)
    if problems:
        sys.exit("error:   the synced Record would be inconsistent; nothing was written.\n"
                 + "\n".join(f"         {p}" for p in problems))
    print(f"{len(added)} new act(s), {len(changed)} row(s) refreshed, {len(rows)} in the Record.")
    for rid in added:
        print(f"  + {rid}")
    for rid, diff in changed:
        print(f"  ~ {rid}: " + ", ".join(f"{k} {old!r} → {new!r}" for k, (old, new) in diff.items()))
    if "--dry-run" not in sys.argv and (added or changed):
        write_record(rows)
        lock_ids(rows)


if __name__ == "__main__":
    main()
