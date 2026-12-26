import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "repo-scout" / "scripts"))
from github_research import collect_activity, audit, normalize_repo, technical_signal, search, ApiError, UTC
from score import evaluate

NOW = dt.datetime(2026, 12, 26, 12, tzinfo=UTC)


def commit(sha, date):
    return {"sha": sha, "commit": {"committer": {"date": date}}, "html_url": f"https://github.com/x/y/commit/{sha}"}


class Fake:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
    def get(self, path, **params):
        self.calls.append((path, params))
        response = self.replies.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class TestResearch(unittest.TestCase):
    def test_paginated_windows_dedup_and_utc(self):
        client = Fake([
            ([commit("a", "2026-12-25T10:00:00Z"), commit("b", "2026-11-27T18:00:00Z")], 'rel="next"'),
            ([commit("b", "2026-11-27T18:00:00Z"), commit("c", "2026-10-12T00:00:00Z")], ""),
        ])
        result = collect_activity(client, "x/y", "main", NOW, 2)
        self.assertEqual(result["windows"]["30"]["commits"], 2)
        self.assertEqual(result["windows"]["90"]["commits"], 3)
        self.assertEqual(result["windows"]["90"]["active_days_utc"], 3)
        self.assertTrue(result["windows"]["90"]["complete"])
        self.assertEqual(client.calls[0][1]["sha"], "main")

    def test_cap_disclosed(self):
        result = collect_activity(Fake([([commit("a", "2026-12-25T10:00:00Z")], 'rel="next"')]), "x/y", "main", NOW, 1)
        self.assertEqual(result["windows"]["90"]["commits"], 1)
        self.assertFalse(result["windows"]["30"]["complete"])

    def test_denial_not_zero(self):
        result = collect_activity(Fake([ApiError(403, "denied")]), "x/y", "main", NOW, 2)
        self.assertIsNone(result["windows"]["30"]["commits"])
        self.assertFalse(result["windows"]["30"]["complete"])

    def test_no_recent_commits_is_zero(self):
        result = collect_activity(Fake([([], "")]), "x/y", "main", NOW, 2)
        self.assertEqual(result["windows"]["90"]["commits"], 0)
        self.assertTrue(result["windows"]["90"]["complete"])

    def test_malformed_date_marks_partial(self):
        result = collect_activity(Fake([([commit("a", "bad")], "")]), "x/y", "main", NOW, 2)
        self.assertFalse(result["windows"]["90"]["complete"])

    def test_distinct_dates_and_release_unknown(self):
        repo = {"full_name":"x/y","html_url":"https://github.com/x/y","default_branch":"main",
                "created_at":"2020-01-01T00:00:00Z","updated_at":"2026-12-26T00:00:00Z",
                "pushed_at":"2026-12-24T00:00:00Z","stargazers_count":0,"license":None}
        result = audit(Fake([(repo, ""), (commit("a", "2026-12-23T00:00:00Z"), ""),
                             ([commit("a", "2026-12-23T00:00:00Z")], ""), ApiError(404,"missing"),
                             ([commit("a", "2026-12-23T00:00:00Z")], ""), ([], "")]),
                       "x/y", NOW, inspect=0)
        self.assertEqual(result["created_at"], repo["created_at"])
        self.assertEqual(result["pushed_at"], repo["pushed_at"])
        self.assertEqual(result["last_default_branch_commit"]["committer_date"], "2026-12-23T00:00:00Z")
        self.assertIsNone(result["first_publication"])
        self.assertIsNone(result["latest_stable_release"])
        self.assertIsNone(result["license_spdx"])
        self.assertEqual(result["stars"], 0)
        self.assertEqual(result["oldest_default_branch_commit"]["sha"], "a")
        self.assertIsNone(result["earliest_visible_release"])

    def test_earliest_release_and_oldest_commit(self):
        repo = {"full_name":"x/y","default_branch":"main"}
        recent=commit("new","2026-12-23T00:00:00Z")
        initial=commit("old","2026-08-03T00:00:00Z")
        early={"tag_name":"v1","published_at":"2026-08-05T00:00:00Z"}
        late={"tag_name":"v2","published_at":"2026-12-23T00:00:00Z"}
        client=Fake([(repo,""),(recent,""),([recent],""),(late,""),
                     ([recent],'<https://api.github.com/repos/x/y/commits?page=34>; rel="last"'),
                     ([initial],""),([late,early],"")])
        r=audit(client,"x/y",NOW,inspect=0)
        self.assertEqual(r["oldest_default_branch_commit"]["sha"], "old")
        self.assertEqual(r["earliest_visible_release"]["tag"],"v1")
        self.assertTrue(r["release_history_complete"])
        self.assertIsNone(r["first_publication"])

    def test_doc_only_not_code(self):
        self.assertEqual(technical_signal([{"filename":"README.md"}, {"filename":"LICENSE"}]), "documentation_or_license_only")
        self.assertEqual(technical_signal([{"filename":"src/main.py"}]), "technical_candidate_review_files")
        self.assertEqual(technical_signal([]), "unknown")

    def test_search_deduplicates(self):
        r = {"full_name":"x/y","stargazers_count":0}
        result = search(Fake([({"items":[r]}, ""), ({"items":[r]}, "")]), ["q1", "q2"], 15)
        self.assertEqual(len(result["candidates"]), 1)
        self.assertEqual(len(result["queries"]), 2)

    def test_repo_normalization(self):
        self.assertEqual(normalize_repo("https://github.com/owner/tool.git"), "owner/tool")
        with self.assertRaises(ValueError):
            normalize_repo("https://example.com/owner/tool")


class TestScoring(unittest.TestCase):
    def data(self):
        return {"weights":{"fit":70,"community":30}, "required_gates":["os"],
                "candidates":[{"name":"specialist","gates":{"os":"pass"},
                    "criteria":{"fit":{"score":5,"evidence":["test"]},"community":{"score":None}}},
                    {"name":"popular","gates":{"os":"fail"},
                    "criteria":{"fit":{"score":2,"evidence":["docs"]},"community":{"score":5,"evidence":["metadata"]}}}]}

    def test_interval_and_gates(self):
        a,b = evaluate(self.data())["results"]
        self.assertEqual((a["score_low"], a["score_high"], a["coverage"]), (70,100,70))
        self.assertEqual(b["gate_status"], "excluded")

    def test_unknown_gate(self):
        d=self.data()
        d["candidates"][0]["gates"]["os"]="unknown"
        self.assertEqual(evaluate(d)["results"][0]["gate_status"],"blocked_pending_verification")

    def test_known_requires_evidence(self):
        d=self.data()
        d["candidates"][0]["criteria"]["fit"]["evidence"]=[]
        with self.assertRaises(ValueError):
            evaluate(d)

    def test_no_missing_criterion(self):
        d=self.data()
        del d["candidates"][0]["criteria"]["community"]
        with self.assertRaises(ValueError):
            evaluate(d)

    def test_weight_validation(self):
        d=self.data()
        d["weights"]["fit"]=60
        with self.assertRaises(ValueError):
            evaluate(d)

    def test_explicit_gate_evidence_status(self):
        d=self.data()
        del d["candidates"][0]["gates"]["os"]
        with self.assertRaises(ValueError):
            evaluate(d)

    def test_manifest(self):
        p=json.loads((ROOT/".claude-plugin/plugin.json").read_text())
        m=json.loads((ROOT/".claude-plugin/marketplace.json").read_text())
        self.assertEqual(p["name"],m["plugins"][0]["name"])
        self.assertEqual(p["version"],m["plugins"][0]["version"])
        self.assertEqual(m["plugins"][0]["source"],"./")
        self.assertTrue((ROOT/"skills/repo-scout/SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
