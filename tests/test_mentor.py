"""Integration checks in isolated practice workspaces. No learner files used."""

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/mentor.py"


class Workspace(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="go mentor ")
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.notes = self.root / "mentoring"
        self.ledger = self.notes / "evidence.jsonl"

    def project(self, path="exercises/19_cancellable_worker_pool"):
        p = self.root / path
        p.mkdir(parents=True)
        src = "main" if path.startswith("http-") else "practice"
        (p / (src + ".go")).write_text("package coding\n")
        (p / (src + "_test.go")).write_text("package coding\n")
        return p

    def cmd(self, *args, event=None, error=None):
        r = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            input=json.dumps(event),
        )
        if error:
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(error, r.stderr)
            return
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def record(self, event, **kwargs):
        return self.cmd("record", event=event, **kwargs)

    def state(self):
        return json.loads((self.notes / "state.json").read_text())

    def review(self):
        return dict(
            id="r1",
            target="19",
            kind="review",
            test="go test ./exercises/19_cancellable_worker_pool",
            summary="Saved attempt",
            feedback="Ran the focused test",
            strength="Bounded calls",
            risk="Exit order",
            result="pass",
            next="Question 1 of 3. Explain cleanup.",
        )

    def test_clean_start_and_later_creation(self):
        self.assertEqual(self.cmd("status")["folders"], 0)
        self.assertFalse(self.notes.exists())
        report = self.cmd("init")
        self.assertEqual(report["current"]["target"], "01")
        self.assertEqual(report["current"]["status"], "Planned")
        self.assertFalse(self.cmd("init")["updated"])
        self.project()
        self.project("http-development/users")
        self.project("drills/queue")
        self.cmd("validate", error="sync")
        self.record(
            dict(
                id="new",
                target="19",
                kind="created",
                summary="Scaffold",
                next="Read the prompt",
            )
        )
        self.cmd("validate")
        self.assertEqual(self.state()["current"]["target"], "19")
        for page in ("LEARNING_PROGRESS", "ROADMAP"):
            text = (self.notes / (page + ".md")).read_text()
            for path in (
                "19_cancellable_worker_pool",
                "http-development/users",
                "drills/queue",
            ):
                self.assertIn(path, text)
        self.assertEqual(self.state()["concepts"], {})
        self.assertFalse(self.cmd("init")["updated"])

    def test_snapshot_and_feedback(self):
        p = self.project()
        f = p / "FEEDBACK.md"
        f.write_text("Earlier review\n")
        self.cmd("init")
        completion = dict(
            id="done",
            target="19",
            kind="complete",
            summary="Assessed",
            next="Revisit",
            focus="cleanup",
        )
        self.record(completion, error="passing review")
        self.assertEqual(self.ledger.read_text(), "")
        self.record(self.review())
        self.record(self.review())
        self.assertEqual(f.read_text().count("Ran the focused test"), 1)
        self.assertIn("Earlier review", f.read_text())
        self.assertIn("Question 1 of 3", self.cmd("init")["current"]["next"])
        self.record(completion)
        self.assertEqual(self.state()["targets"]["19"]["status"], "Completed")
        self.assertEqual(self.state()["queue"]["19"]["stage"], 0)
        (p / "practice.go").write_text("package changed")
        self.cmd("validate", error="sync")
        self.assertEqual(self.cmd("init")["current"]["status"], "Changed since review")
        self.record({**completion, "id": "again"}, error="passing review")
        self.cmd("validate")

    def test_reset_and_cold_resume(self):
        p = self.project()
        self.project("exercises/01_two_sum")
        self.record(self.review())
        before = self.ledger.read_bytes()
        self.assertIn("mentoring/evidence.jsonl", self.cmd("reset")["preview"])
        self.assertEqual(self.ledger.read_bytes(), before)
        self.cmd("reset", "--confirm", "--start", "999", error="Unknown")
        self.assertEqual(self.ledger.read_bytes(), before)
        result = self.cmd("reset", "--confirm", "--start", "19")
        with zipfile.ZipFile(self.root / result["private_backup"]) as z:
            self.assertEqual(z.read("mentoring/evidence.jsonl"), before)
        self.assertEqual(self.cmd("init")["current"]["target"], "19")
        self.assertEqual(self.state()["queue"], {})
        self.assertEqual(self.state()["concepts"], {})
        self.assertIsNone(self.state()["last_completed"])
        self.assertNotIn("Saved attempt", self.ledger.read_text())
        self.assertNotIn("Ran the focused test", (p / "FEEDBACK.md").read_text())
        self.assertEqual((p / "practice.go").read_text(), "package coding\n")
        self.assertEqual((p / "practice_test.go").read_text(), "package coding\n")
        self.cmd("validate")
        self.cmd("reset", "--confirm")
        self.assertEqual(self.cmd("init")["current"]["target"], "01")
        self.assertEqual(self.ledger.read_bytes(), b"")

    def test_assistance_and_spacing(self):
        self.project()
        self.project("exercises/01_two_sum")
        self.cmd("init", "--start", "1")
        e = dict(
            id="rec1",
            kind="recall",
            target="19",
            concept="Queue",
            question="What blocks?",
            answer="A send",
            summary="Answered with help",
            focus="Queue limits",
            rating="guided",
            support=3,
            date="2026-01-01",
            status="guided",
            hypothesis="Confusing occupied and allocated slots",
        )
        self.record(e)
        self.assertEqual(self.state()["queue"]["19"]["due"], "2026-01-02")
        self.assertIn("Confusing", (self.notes / "LEARNER_PROFILE.md").read_text())
        self.record({**e, "id": "bad", "rating": "independent"}, error="unaided")
        good = dict(
            e,
            id="rec2",
            summary="Explained without help",
            rating="independent",
            status="independent",
            reasoning="No receiver",
            support=0,
            date="2026-01-02",
            resolution="retired",
            correction="Confirmed scope",
        )
        del good["hypothesis"]
        self.record(good)
        self.assertNotIn("Confusing", (self.notes / "LEARNER_PROFILE.md").read_text())
        self.assertEqual(self.state()["queue"]["19"]["stage"], 1)
        self.record(dict(good, id="soon", status="retained"), error="Early recall")
        retry = dict(good, id="same", status="retained")
        del retry["rating"]
        self.record(retry, error="different day")
        self.record(dict(good, id="rec3", status="retained", date="2026-01-03"))
        self.assertEqual(self.state()["queue"]["19"]["due"], "2026-01-06")
        self.assertEqual(self.state()["current"]["target"], "01")
        self.record(dict(e, id="miss", rating="missed", date="2026-01-06"))
        self.assertEqual(self.state()["queue"]["19"]["stage"], 0)

    def test_preserve_manual_notes_and_repair_views(self):
        self.project()
        self.cmd("init")
        f = self.notes / "LEARNING_PROGRESS.md"
        f.write_text(
            f.read_text().replace("Read the prompt", "stale") + "\nprivate notes"
        )
        self.cmd("validate", error="sync")
        self.cmd("sync")
        self.assertNotIn("stale", f.read_text())
        self.assertIn("private notes", f.read_text())
        self.assertEqual(self.cmd("sync")["updated"], [])

    def test_group_keeps_remaining_drills_and_paused_exercise(self):
        self.project("exercises/01_two_sum")
        self.project("exercises/02_reverse_string")
        self.project()
        self.cmd("init", "--start", "19")
        seeds = [
            dict(
                kind="note",
                id="seed-" + k,
                target=k,
                summary="One a day",
                rating="queue",
                due="2026-01-01",
                group="practice",
                focus="Recall",
                date="2026-01-01",
            )
            for k in ("01", "02")
        ]
        self.record(seeds)
        self.record(
            dict(
                id="rev",
                kind="recall",
                target="01",
                concept="lookup",
                summary="Explained",
                question="How?",
                answer="Map",
                reasoning="Fast lookup",
                date="2026-01-03",
                rating="independent",
                status="independent",
                support=0,
                focus="Explain",
            )
        )
        self.assertEqual(self.state()["queue"]["02"]["due"], "2026-01-04")
        self.assertEqual(self.state()["current"]["target"], "19")
        self.cmd("validate")

    def test_resume_exact_question_then_clear_without_assessing_pause(self):
        self.project()
        text = "Question 2 of 3. Where could this goroutine be blocked?"
        self.record(
            dict(
                id="pending",
                kind="pause",
                target="19",
                summary="Awaiting reply",
                next=text,
                question=text,
            )
        )
        resumed = self.cmd("init")
        self.assertEqual(resumed["current"]["pending_question"], text)
        self.assertEqual(resumed["observations"], 0)
        self.assertEqual(self.cmd("init")["updated"], [])
        self.record(
            dict(
                id="response",
                kind="answer",
                target="19",
                summary="Identified read",
                concept="Blocking",
                question=text,
                answer="Waiting on input",
                next="Check an idle pool",
            )
        )
        self.assertNotIn("pending_question", self.cmd("init")["current"])
        self.assertEqual(self.state()["observations"], 1)
        self.cmd("validate")

    def test_reject_data_loss(self):
        self.project()
        self.notes.mkdir()
        progress = self.notes / "LEARNING_PROGRESS.md"
        progress.write_text("old history")
        self.cmd("init", error="Existing records")
        self.assertEqual(progress.read_text(), "old history")
        progress.unlink()
        self.record(self.review())
        self.record(dict(self.review(), feedback="changed"), error="ID reused")
        previous = progress.read_bytes()
        self.ledger.write_text("bad JSON\n")
        self.cmd("sync", error="Bad observation")
        self.ledger.write_text("")
        self.cmd("sync", error="shortened")
        self.assertEqual(progress.read_bytes(), previous)

    def test_reject_duplicate_and_unsafe_targets(self):
        p = self.project()
        link = p / "FEEDBACK.md"
        link.symlink_to(self.root / "another")
        self.cmd("init", error="Linked feedback")
        self.assertFalse((self.root / "another").exists())
        link.unlink()
        self.project("exercises/19_other")
        self.cmd("init", error="Duplicate")
        self.assertFalse(self.ledger.exists())


if __name__ == "__main__":
    unittest.main()
