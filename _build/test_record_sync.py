#!/usr/bin/env python3
"""
Checks the Record sync's merge rules against a fake Koios. No network.

    python3 _build/test_record_sync.py

The rules it holds the sync to:
  - new chain acts are added; a second run with nothing new changes nothing;
  - maintainer fields (framework, note, rationale, postures, moments) and hand-added rows survive;
  - a row with an action but no tx is claimed by the vote on that action, keeping its id;
  - a row the chain has nothing for stays empty (nothing is inferred);
  - an outcome that changes on chain is refreshed;
  - a Koios response of an unexpected shape stops the sync before anything is written.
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
        return [{"proposal_id": "ga_withdrawal", "vote_tx_hash": "c" * 64, "block_time": 1796000000,
                 "vote": "Abstain"}]
    if path == "drep_updates" and params["_drep_id"] == NEW:
        return [{"update_tx_hash": "d" * 64, "block_time": 1780000000, "action": "registered",
                 "meta_url": "https://example/drep.json"}]
    if path == "drep_updates":
        return []
    if path == "proposal_list":
        pid = params["proposal_id"][3:]
        out = {"proposal_type": "TreasuryWithdrawals", "meta_json": {"body": {"title": f"Title of {pid}"}}}
        if pid == "ga_constitution":
            out.update(proposal_type="NewConstitution", enacted_epoch=550)
        if pid == "ga_withdrawal" and STATE["expired"]:
            out["expired_epoch"] = 677
        return [out]
    raise AssertionError(f"unexpected call {path}")


def sync():
    rows, added, changed = rs.merge(rs.load_record(), rs.chain_rows([OLD, NEW]))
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
            {"id": "never-voted", "act": None, "action": "ga_absent", "tx": None, "framework": True},
            {"id": "survey-dev", "act": "survey", "title": "Developer Ecosystem Survey", "note": "by hand"},
        ]))

        added, changed = sync()
        assert len(added) == 3, added                       # params vote, withdrawal vote, registration
        claimed = rows_by("id", "constitution-v1")[0]
        assert claimed["tx"] == "a" * 64 and claimed["token"] == "YES" and claimed["act"] == "vote"
        assert claimed["outcome"] == "enacted" and claimed["framework"] is True
        assert len(rows_by("action", "ga_constitution")) == 1
        absent = rows_by("id", "never-voted")[0]
        assert absent["act"] is None and absent["tx"] is None and absent.get("token") is None
        assert rows_by("id", "survey-dev")[0]["note"] == "by hand"
        assert rows_by("action", "ga_withdrawal")[0]["outcome"] == "live"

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
        rs.get = lambda p, q: [{"unexpected": True}] if q.get("offset", 0) == 0 else []
        try:
            rs.chain_rows([NEW])
        except rs.SyncError:
            pass
        else:
            raise AssertionError("an unexpected Koios shape should stop the sync")
        assert rs.RECORD.read_text() == before

    print("record sync: OK")


if __name__ == "__main__":
    main()
