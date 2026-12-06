#!/usr/bin/env python3
"""
Checks the Record sync's merge rules against a fake Koios. No network.

    python3 _build/test_record_sync.py

The rules it holds the sync to:
  - new chain acts are added; a second run with nothing new changes nothing;
  - maintainer fields (framework, note, rationale, postures, moments) and hand-added rows survive;
  - a row with an action but no tx is claimed by the vote on that action, keeping its id;
  - a row the chain has no vote for keeps act, tx, date and token empty (nothing is inferred), and
    gets only what the chain says about the action;
  - an outcome that changes on chain is refreshed; an expiry reads as expired, not dropped;
  - votes on several actions in one transaction are each their own row (the PR #11 failure);
  - a Koios response of an unexpected shape stops the sync before anything is written;
  - record_problems catches a rationale row carrying another action, duplicate acts and ids,
    and an archived rationale with no row.
"""

import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_sync as rs  # noqa: E402

OLD = "drep1old"
NEW = "drep1new"
STATE = {"expired": False}


def fake_get(path, params):
    if params.get("offset", 0) > 0:
        return []
    if path == "drep_votes" and params["_drep_id"] == OLD:
        return [{"proposal_id": "ga_constitution", "vote_tx_hash": "a" * 64, "block_time": 1738300000,
                 "vote": "Yes", "meta_url": "https://example/anchor.json"},
                {"proposal_id": "ga_params", "vote_tx_hash": "b" * 64, "block_time": 1739500000,
                 "vote": "No", "meta_url": None}]
    if path == "drep_votes":
        shared = {"vote_tx_hash": "e" * 64, "block_time": 1785000000, "meta_url": "https://example/e.json"}
        return [{"proposal_id": "ga_withdrawal", "vote_tx_hash": "c" * 64, "block_time": 1796000000,
                 "vote": "Abstain", "meta_url": None},
                # One transaction carrying three votes, as in PR #11: two claim waiting rows.
                {**shared, "proposal_id": "gov_action1prime", "vote": "No"},
                {**shared, "proposal_id": "gov_action1ncl", "vote": "No"},
                {**shared, "proposal_id": "gov_action1extra", "vote": "Abstain"}]
    if path == "drep_updates" and params["_drep_id"] == NEW:
        return [{"update_tx_hash": "d" * 64, "block_time": 1780000000, "action": "registered",
                 "meta_url": "https://example/drep.json"}]
    if path == "drep_updates":
        return []
    if path == "proposal_list":
        pid = params["proposal_id"][3:]
        out = {"proposal_type": "TreasuryWithdrawals", "meta_json": {"body": {"title": f"Title of {pid}"}},
               "block_time": 1735000000}
        if pid == "ga_constitution":
            out.update(proposal_type="NewConstitution", enacted_epoch=550)
        if pid == "ga_withdrawal" and STATE["expired"]:
            out.update(expired_epoch=677, dropped_epoch=677)   # db-sync sets both on expiry
        if pid == "ga_params":
            out.update(dropped_epoch=600)                       # dropped alone: a dependency expired
        if pid == "gov_action1ncl":
            out.update(proposal_type="InfoAction", expired_epoch=650, dropped_epoch=650)
        return [out]
    raise AssertionError(f"unexpected call {path}")


def sync():
    fresh, cache = rs.chain_rows([OLD, NEW])
    rows, added, changed = rs.merge(rs.load_record(), fresh)
    changed += rs.refresh_unvoted(rows, cache)
    rs.write_record(rows)
    return added, changed


def rows_by(key, value):
    return [r for r in yaml.safe_load(rs.RECORD.read_text()) if r.get(key) == value]


def main():
    rs.get = fake_get
    with tempfile.TemporaryDirectory() as tmp:
        rs.RECORD = Path(tmp) / "record.yml"
        rs.RECORD.write_text(yaml.safe_dump([
            {"id": "constitution-v1", "act": None, "action": "ga_constitution", "tx": None,
             "framework": True, "rationale": "constitution-v1", "note": None, "postures": [], "moments": []},
            {"id": "prime-row", "act": None, "action": "gov_action1prime", "tx": None, "framework": True},
            {"id": "ncl-row", "act": None, "action": "gov_action1ncl", "tx": None, "framework": True},
            {"id": "never-voted", "act": None, "action": "ga_absent", "tx": None, "framework": True},
            {"id": "survey-dev", "act": "survey", "title": "Developer Ecosystem Survey", "note": "by hand"},
        ]))

        added, changed = sync()
        assert len(added) == 4, added      # params, withdrawal, the shared tx's third vote, registration
        claimed = rows_by("id", "constitution-v1")[0]
        assert claimed["tx"] == "a" * 64 and claimed["token"] == "YES" and claimed["act"] == "vote"
        assert claimed["outcome"] == "enacted" and claimed["framework"] is True
        assert len(rows_by("action", "ga_constitution")) == 1
        absent = rows_by("id", "never-voted")[0]
        assert absent["act"] is None and absent["tx"] is None and absent.get("token") is None
        assert absent.get("date") is None                      # no act, so no act date
        assert absent["title"] == "Title of ga_absent" and absent["proposed"] == "2024-12-24"
        assert absent["checked"] == rs.TODAY()                # read, and no act found
        assert "checked" not in rows_by("id", "constitution-v1")[0]
        assert rows_by("id", "survey-dev")[0]["note"] == "by hand"
        assert rows_by("action", "ga_withdrawal")[0]["outcome"] == "live"
        assert rows_by("action", "ga_withdrawal")[0]["anchor"] is None   # chain shows no anchor

        shared = rows_by("tx", "e" * 64)
        assert sorted(r["action"] for r in shared) == ["gov_action1extra", "gov_action1ncl", "gov_action1prime"]
        assert rows_by("id", "prime-row")[0]["action"] == "gov_action1prime"
        assert rows_by("id", "prime-row")[0]["token"] == "NO"
        assert rows_by("id", "ncl-row")[0]["action"] == "gov_action1ncl"
        assert rows_by("id", "ncl-row")[0]["tx"] == "e" * 64
        assert rows_by("id", "ncl-row")[0]["outcome"] == "expired"
        assert rows_by("action", "ga_params")[0]["outcome"] == "dropped"
        extra = rows_by("action", "gov_action1extra")[0]
        assert extra["id"] == "vote-eeeeeeeeee-1extra" and extra["token"] == "ABSTAIN"

        for row in (rows := yaml.safe_load(rs.RECORD.read_text())):
            if row.get("action") == "ga_params":
                row["note"], row["framework"] = "Outside the framework.", False
        rs.RECORD.write_text(yaml.safe_dump(rows))

        assert sync() == ([], []), "a second run with nothing new should change nothing"

        STATE["expired"] = True
        added, changed = sync()
        assert not added and [c[1] for c in changed] == [{"outcome": ("live", "expired")}], changed
        params = rows_by("action", "ga_params")[0]
        assert params["note"] == "Outside the framework." and params["framework"] is False

        before = rs.RECORD.read_text()
        missing_anchor = lambda p, q: ([{"proposal_id": "x", "vote_tx_hash": "f" * 64, "block_time": 1,
                                          "vote": "Yes"}] if p == "drep_votes" and q.get("offset", 0) == 0 else [])
        rs.get = missing_anchor
        try:
            rs.chain_rows([NEW])
        except rs.SyncError:
            pass
        else:
            raise AssertionError("a vote row without meta_url should stop the sync")

        rs.get = lambda p, q: [{"unexpected": True}] if q.get("offset", 0) == 0 else []
        try:
            rs.chain_rows([NEW])
        except rs.SyncError:
            pass
        else:
            raise AssertionError("an unexpected Koios shape should stop the sync")
        assert rs.RECORD.read_text() == before

    check_problems()
    print("record sync: OK")


def check_problems():
    """record_problems against the real archive."""
    rows = yaml.safe_load((rs.ROOT / "content" / "log" / "record.yml").read_text())
    assert rs.record_problems(rows) == [], rs.record_problems(rows)
    gaid = {r["id"]: r["action"] for r in rows}

    swapped = [dict(r) for r in rows]
    prime = next(r for r in swapped if r["id"] == "cardano-prime")
    prime.update(action=gaid["ncl-500m-increase"], tx="t1", credential="c")
    assert any("cardano-prime" in p and "same action" in p for p in rs.record_problems(swapped))

    dup = [dict(r) for r in rows] + [{"id": "cardano-prime", "act": "vote"}]
    assert any("used twice" in p for p in rs.record_problems(dup))

    same = [dict(r) for r in rows] + [{"id": "a", "tx": "t", "credential": "c", "action": "x"},
                                      {"id": "b", "tx": "t", "credential": "c", "action": "x"}]
    assert any("same act" in p for p in rs.record_problems(same))

    orphan = [r for r in rows if r["id"] != "scalus-2026"]
    assert any('"scalus-2026" has no Record row' in p for p in rs.record_problems(orphan))


if __name__ == "__main__":
    main()
