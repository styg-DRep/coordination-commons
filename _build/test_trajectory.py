#!/usr/bin/env python3
"""
Checks the trajectory log's rules (_build/trajectory.py) against small fixtures. No network.

    python3 _build/test_trajectory.py

Each case builds a base checkout and a changed checkout in a temporary directory and asserts that
the rule fires (or does not). Draft entries are exempt from the base-branch rules; reviewed
entries are not.
"""

import copy
import datetime as dt
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trajectory as T  # noqa: E402

TODAY = dt.date(2026, 12, 6)


def posture(**kw):
    p = {"id": "ER-01", "kind": "posture", "title": "T", "posture": "P", "source": {"key": "OZ", "entry": "T-1"},
         "derivation": "D", "lift": ["x"], "harden": [], "review_by": "2027-01-15", "review_events": [],
         "status": "live", "threads": ["TL-01"], "history": [{"date": "2026-12-03", "change": "opened"}]}
    p.update(kw)
    return p


def thread(**kw):
    t = {"id": "TL-01", "kind": "thread", "title": "T", "state": "accumulating",
         "instances": [{"source": "OZ", "entry": "T-2", "note": "first"}],
         "reading_history": [{"date": "2026-12-03", "change": "opened"}]}
    t.update(kw)
    return t


def calib(**kw):
    c = {"id": "CAL-01", "kind": "calibration", "title": "T", "opened": "2026-12-03", "test": "X would show it wrong",
         "readings": [{"review": "SR-2027-01", "date": "2027-01-15", "reading": "held"}]}
    c.update(kw)
    return c


RX = {"id": "RX-01", "title": "Priors", "opened": "2026-10-08", "status": "carried", "draft": False,
      "body": "Text.", "annotations": ["**2026-12-04** — first note."]}


ENTITY = {"id": "e1", "name": "E", "kind": "institution",
          "in_scope_because": [{"claim": "c", "read_in": ["OZ"], "evidence": [{"gaid": "gov_action1x"}]}]}


def write(root, postures=(), threads=(), calibs=(), rx=(RX,), body="Reading.", entities=(ENTITY,)):
    log = Path(root) / "content" / "log"
    for d in ("postures", "threads", "calibration"):
        (log / d).mkdir(parents=True, exist_ok=True)
    (log / "sources.yml").write_text(yaml.safe_dump([{"key": "OZ", "title": "OZ", "record": ["r1"]}]))
    (log / "record.yml").write_text(yaml.safe_dump([{"id": "r1", "act": "vote"}]))
    (log / "entities.yml").write_text(yaml.safe_dump(list(entities)))
    for kind, items in (("postures", postures), ("threads", threads), ("calibration", calibs)):
        for i in items:
            (log / kind / f"{i['id']}-x.md").write_text("---\n" + yaml.safe_dump(i, sort_keys=False) + "---\n\n" + body + "\n")
    text = "---\nkind: reflexive-register\n---\n"
    for r in rx:
        text += (f"\n## {r['id']} · {r['title']}\nopened: {r['opened']}\nstatus: {r['status']}\n"
                 + ("draft: true\n" if r.get("draft") else "") + f"\n{r['body']}\n")
        if r["annotations"]:
            text += "\n### Annotations\n" + "".join(f"- {a}\n" for a in r["annotations"])
        if r.get("history"):
            text += "\n### History\n" + "".join(f"- {h}\n" for h in r["history"])
        if r.get("watch"):
            text += "\n### Watch\n" + "".join(f"- {w}\n" for w in r["watch"])
    (log / "reflexive.md").write_text(text)


def run(base_kw, head_kw, head_body="Reading."):
    with tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as h:
        write(b, **base_kw)
        write(h, body=head_body, **head_kw)
        return T.problems(Path(h), Path(b), today=TODAY)


def fires(result, text):
    errors, warnings = result
    return any(text in m for m in errors + warnings)


def main():
    ok = {"postures": [posture()], "threads": [thread()], "calibs": [calib()]}
    assert run(ok, ok) == ([], []), run(ok, ok)

    # postures
    assert fires(run(ok, {**ok, "postures": [posture(review_by=None)]}), "has no `review_by`")
    assert not fires(run(ok, {**ok, "postures": [posture(review_by=None, draft=True)]}), "has no `review_by`")
    assert fires(run(ok, {**ok, "postures": [posture(status="suspended")]}), "is not set by hand")
    assert fires(run(ok, {**ok, "postures": [posture(review_by="2026-11-01")]}), "is suspended")
    later = posture(review_by="2027-02-15", history=posture()["history"] + [{"date": "2027-01-15", "change": "deferred"}])
    assert fires(run(ok, {**ok, "postures": [later]}), "without a new history entry giving a `reason`")
    later["history"][-1]["reason"] = "awaiting the resubmission"
    assert not fires(run(ok, {**ok, "postures": [later]}), "without a new history entry")
    draft_base = {**ok, "postures": [posture(draft=True)]}
    assert not fires(run(draft_base, {**ok, "postures": [posture(review_by="2027-03-01")]}), "without a new history")
    assert fires(run(ok, {**ok, "postures": [posture(history=[])]}), "history entries were removed")

    # any change to a reviewed posture is recorded: one new entry covers several changes
    reworded = posture(posture="P, narrowed", lift=["x", "y"])
    t = run(ok, {**ok, "postures": [reworded]})
    assert fires(t, "`lift`, `posture` changed without a new history entry"), t
    noted = posture(posture="P, narrowed", lift=["x", "y"],
                    history=posture()["history"] + [{"date": "2026-12-08", "change": "narrowed after re-reading T-1"}])
    assert not fires(run(ok, {**ok, "postures": [noted]}), "without a new history entry")
    assert fires(run(ok, {**ok, "postures": [posture(status="closed")]}), "`status` changed")
    assert fires(run(ok, ok, head_body="A rewritten note."), "the text changed without a new history entry")
    assert not fires(run(draft_base, {**ok, "postures": [reworded]}), "without a new history entry"), \
        "a first review, from draft, needs no entry"
    assert not fires(run(ok, ok), "without a new history entry"), "nothing changed, nothing to record"
    assert fires(run(ok, {**ok, "postures": [posture(source={"key": "ZZ", "entry": "T-1"})]}), 'source "ZZ"')
    assert fires(run(ok, {**ok, "postures": [posture(threads=["TL-09"])]}), "names thread TL-09")

    # threads
    removed = thread(instances=[{"source": "OZ", "entry": "T-3", "note": "other"}])
    assert fires(run(ok, {**ok, "threads": [removed]}), "was removed or edited")
    retracted = thread(instances=[{"source": "OZ", "entry": "T-2", "note": "first", "retracted": True,
                                   "retracted_reason": "misread"}])
    assert not fires(run(ok, {**ok, "threads": [retracted]}), "was removed or edited")
    no_reason = thread(instances=[{"source": "OZ", "entry": "T-2", "note": "first", "retracted": True}])
    assert fires(run(ok, {**ok, "threads": [no_reason]}), "without a `retracted_reason`")
    appended = thread(instances=thread()["instances"] + [{"source": "OZ", "entry": "T-9", "note": "new"}])
    assert run(ok, {**ok, "threads": [appended]}) == ([], [])
    assert fires(run(ok, ok, head_body="A new reading."), "without a new `reading_history` entry")
    rh = thread(reading_history=thread()["reading_history"] + [{"date": "2026-12-06", "change": "re-read"}])
    assert not fires(run(ok, {**ok, "threads": [rh]}, head_body="A new reading."), "reading_history")
    draft_t = {**ok, "threads": [thread(draft=True)]}
    assert not fires(run(draft_t, {**ok, "threads": [removed]}), "was removed or edited")

    # reflexive register
    resolved = dict(RX, status="resolved")
    assert fires(run(ok, {**ok, "rx": (resolved,)}), "never closed, resolved or discharged")
    edited = dict(RX, annotations=["**2026-12-04** — changed."])
    assert fires(run(ok, {**ok, "rx": (edited,)}), "annotations were removed or edited")
    added = dict(RX, annotations=RX["annotations"] + ["**2026-12-06** — second note."])
    assert run(ok, {**ok, "rx": (added,)}) == ([], [])
    assert fires(run(ok, {**ok, "rx": ()}), "was removed. The register only grows")

    # calibration
    changed = calib(readings=[{"review": "SR-2027-01", "date": "2027-01-15", "reading": "rewritten"}])
    assert fires(run(ok, {**ok, "calibs": [changed]}), "was edited or removed")

    # reviewed entries stay reviewed, and stay
    assert fires(run(ok, {**ok, "postures": []}), "Posture ER-01 was removed")
    assert fires(run(ok, {**ok, "threads": []}), "Thread TL-01 was removed")
    assert fires(run(ok, {**ok, "calibs": []}), "Calibration item CAL-01 was removed")
    assert fires(run(ok, {**ok, "postures": [posture(draft=True)]}), "marked draft again")
    assert fires(run(ok, {**ok, "rx": (dict(RX, draft=True),)}), "marked draft again")
    assert not fires(run(draft_base, {**ok, "postures": []}), "was removed")

    # read_with names something real
    assert fires(run(ok, {**ok, "threads": [thread(read_with=["RX-09"])]}), "read_with names RX-09")
    assert not fires(run(ok, {**ok, "threads": [thread(read_with=["RX-01"])]}), "read_with")

    # a reviewed calibration item says what would show it wrong; sources are outside urls
    assert fires(run(ok, {**ok, "calibs": [calib(test=None)]}), "has no `test`")
    assert not fires(run(ok, {**ok, "calibs": [calib(test=None, draft=True)]}), "has no `test`")
    assert fires(run(ok, {**ok, "calibs": [calib(sources=[{"url": "content/log/x.md"}])]}), "outside primary source")
    bad_reading = [{"review": "SR-2027-01", "date": "2027-01-15", "reading": "held", "sources": [{"url": "log/er-01"}]}]
    assert fires(run(ok, {**ok, "calibs": [calib(readings=bad_reading)]}), "a reading's `sources`")

    # a reviewed entity claim carries evidence
    bare = dict(ENTITY, in_scope_because=[{"claim": "c", "read_in": ["OZ"]}])
    assert fires(run(ok, {**ok, "entities": (bare,)}), "has no `evidence`")
    assert not fires(run(ok, {**ok, "entities": (dict(bare, draft=True),)}), "has no `evidence`")

    # history on every kind: calibration items
    retested = calib(test="Y would show it wrong")
    assert fires(run(ok, {**ok, "calibs": [retested]}), "Calibration item CAL-01: `test` changed without a new history entry")
    logged = calib(test="Y would show it wrong", history=[{"date": "2027-01-20", "change": "test sharpened"}])
    assert not fires(run(ok, {**ok, "calibs": [logged]}), "without a new history entry")
    more = calib(readings=calib()["readings"] + [{"review": "SR-2027-05", "date": "2027-05-15", "reading": "held again"}])
    assert not fires(run(ok, {**ok, "calibs": [more]}), "without a new history entry"), "a new reading is its own record"
    assert fires(run({**ok, "calibs": [logged]}, {**ok, "calibs": [retested]}), "history entries were removed")
    assert fires(run(ok, {**ok, "calibs": [calib(history=[{"change": "x"}])]}), "needs a `date` and a `change`")
    assert not fires(run({**ok, "calibs": [calib(draft=True)]}, {**ok, "calibs": [retested]}), "history"), \
        "a first review needs no entry"

    # reflexive entries
    rx_edit = dict(RX, body="Text, rewritten.")
    assert fires(run({**ok, "rx": (RX,)}, {**ok, "rx": (rx_edit,)}), "the text changed without a new line under `### History`")
    rx_logged = dict(rx_edit, history=["**2027-01-20** — text rewritten after the seam review"])
    assert not fires(run({**ok, "rx": (RX,)}, {**ok, "rx": (rx_logged,)}), "### History")
    rx_annot = dict(RX, annotations=RX["annotations"] + ["**2027-01-20** — a second note."])
    assert not fires(run({**ok, "rx": (RX,)}, {**ok, "rx": (rx_annot,)}), "History"), "an annotation needs no history line"
    assert fires(run(ok, {**ok, "rx": (dict(RX, history=["rewritten in January"]),)}), "must open with its date in bold")
    assert fires(run({**ok, "rx": (rx_logged,)}, {**ok, "rx": (rx_edit,)}), "history lines were removed or edited")

    # entities
    claim_edit = dict(ENTITY, in_scope_because=[dict(ENTITY["in_scope_because"][0], claim="c, narrowed")])
    assert fires(run(ok, {**ok, "entities": (claim_edit,)}), 'Entity "e1": `in_scope_because` changed without a new history entry')
    claim_logged = dict(claim_edit, history=[{"date": "2027-01-20", "change": "claim narrowed to its evidence"}])
    assert not fires(run(ok, {**ok, "entities": (claim_logged,)}), "without a new history entry")
    assert fires(run(ok, {**ok, "entities": ()}), 'Entity "e1" was removed')

    # watch: on postures, reflexive entries and entities
    assert not fires(run(ok, {**ok, "postures": [posture(watch=["T-12: alignment cited as a reason for NO"],
        history=posture()["history"] + [{"date": "2026-12-08", "change": "watch list added"}])]}), "watch")
    assert fires(run(ok, {**ok, "postures": [posture(watch="T-12")]}), "`watch` must be a list")
    assert fires(run(ok, {**ok, "postures": [posture(watch=["T-12"])]}), "`watch` changed without a new history entry")
    rx_w = dict(RX, watch=["whether readings name the prior they departed from"])
    assert fires(run({**ok, "rx": (RX,)}, {**ok, "rx": (rx_w,)}), "the watch list changed without a new line")
    rx_w_logged = dict(rx_w, history=["**2026-12-08** — watch list added"])
    assert not fires(run({**ok, "rx": (RX,)}, {**ok, "rx": (rx_w_logged,)}), "### History")
    loaded = []
    with tempfile.TemporaryDirectory() as d:
        write(d, **{**ok, "rx": (rx_w_logged,)})
        loaded = T.load(Path(d))["reflexive"][0]
    assert loaded["watch"] == rx_w["watch"] and loaded["history"] == rx_w_logged["history"], loaded
    assert fires(run(ok, {**ok, "entities": (dict(ENTITY, watch=[""]),)}), "`watch` must be a list")

    # the real log, as seeded
    errors, _ = T.problems(T.ROOT, None, today=TODAY)
    assert errors == [], errors
    print("trajectory log rules: OK")


if __name__ == "__main__":
    main()
