import test_mentor


class Routing(test_mentor.unittest.TestCase):
    setUp = test_mentor.Workspace.setUp
    cmd = test_mentor.Workspace.cmd
    record = test_mentor.Workspace.record
    def test_placement(self):
        self.assertEqual(self.cmd("init")["profile"]["phase"], "new")
        prefs = dict(
            id="configure",
            kind="configure",
            target="01",
            summary="setup",
            style="adaptive",
            minutes=20,
            limit=0,
            goal="projects",
            level="switching",
            assessment="start",
            objective="Build a tool",
        )
        r = self.record(prefs)
        for i, grade in enumerate(["clear", "partial", "gap"]):
            q = r["profile"]["question"]
            self.assertEqual(self.cmd("init")["profile"]["question"], q)
            r = self.record(
                dict(
                    id=f"step{i}",
                    target="01",
                    kind="placement",
                    summary="check",
                    answer="prediction",
                    reasoning="test",
                    grade=grade,
                    question=q,
                )
            )
        self.assertEqual(r["profile"]["phase"], "placed")
        self.assertEqual(r["profile"]["up_next"][0], "30")
        self.assertEqual(r["observations"], 0)
        r = self.record(dict(prefs, id="change", assessment="keep", goal="cloud"))
        self.assertIn("22", r["profile"]["route"])
        self.assertEqual(len(r["profile"]["checks"]), 3)
        self.cmd("validate")
        self.assertEqual(self.cmd("reset", "--confirm")["profile"]["phase"], "new")

    def test_skip_and_focus(self):
        self.cmd("init", "--start", "19")
        prefs = dict(
            id="p",
            kind="configure",
            target="19",
            summary="setup",
            style="guided",
            minutes=30,
            limit=2,
            goal="general",
            level="new",
            assessment="skip",
            objective="Learn",
        )
        r = self.record(prefs)
        self.assertEqual(r["profile"]["up_next"][0], "28")
        self.assertEqual(r["current"]["target"], "19")
        self.record(dict(prefs, id="invalid", minutes=0), error="minutes")
