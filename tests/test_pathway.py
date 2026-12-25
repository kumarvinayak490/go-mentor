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
        self.assertEqual(r["profile"]["up_next"][0], "01")
        self.assertEqual(r["observations"], 0)
        r = self.record(dict(prefs, id="change", assessment="keep", goal="cloud"))
        self.assertEqual(r["profile"]["goals"], ["cloud"])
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
        self.assertEqual(r["profile"]["up_next"][0], "01")
        self.assertEqual(r["current"]["target"], "19")
        self.record(dict(prefs, id="invalid", minutes=0), error="minutes")

    state = test_mentor.Workspace.state
    project = test_mentor.Workspace.project

    def prefs(self, **kw):
        base = dict(
            id="prefs",
            kind="configure",
            target="01",
            summary="setup",
            style="guided",
            minutes=25,
            limit=3,
            goal="backend",
            goals="backend,interviews,dsa",
            level="intermediate",
            assessment="start",
            objective="API and coding interviews",
        )
        return dict(base, **kw)

    def test_mixed_goals(self):
        r = self.record(self.prefs())
        for i, topic in enumerate(["go", "backend", "dsa"]):
            self.assertEqual(r["profile"]["topic"], topic)
            r = self.record(
                dict(
                    id=f"answer-{i}",
                    kind="placement",
                    target="01",
                    summary="test",
                    question=r["profile"]["question"],
                    answer="example",
                    grade="partial",
                    reasoning="Needs clarification",
                )
            )
        items = self.state()["targets"]
        self.assertEqual(r["current"]["target"], "01")
        self.assertEqual(items["01"]["slug"], "validation")
        self.assertEqual(
            [items[k]["track"] for k in ("02", "03", "04")],
            ["backend", "interviews", "dsa"],
        )
        route = r["profile"]["route"]
        self.assertEqual(route, [f"{i + 1:02d}" for i in range(len(route))])
        self.assertEqual(len({items[k]["catalog_id"] for k in route}), len(route))
        self.project("exercises/01_validation")
        self.record(
            dict(
                id="created",
                kind="created",
                target="01",
                summary="setup",
                next="Try it",
            )
        )
        self.record(
            self.prefs(
                id="edit", goal="projects", goals="projects,cloud", assessment="keep"
            )
        )
        self.assertEqual(self.state()["targets"]["01"]["catalog_id"], "31")
        self.cmd("validate")

    def test_old_ledger(self):
        self.notes.mkdir()
        old = self.prefs(date="2026-01-01", assessment="skip")
        del old["goals"]
        self.ledger.write_text(test_mentor.json.dumps(old) + "\n")
        self.assertEqual(self.cmd("init")["current"]["target"], "31")
        self.cmd("validate")

    def test_duplicate_goals(self):
        self.record(self.prefs(goals="backend,backend"), error="distinct")

    def test_placement_grid(self):
        import itertools
        import sys

        sys.path.insert(0, str(test_mentor.SCRIPT.parent))
        from pathway import personalize, LEVELS, TRACKS

        try:
            for goal, level in itertools.product(TRACKS, LEVELS):
                for grades in itertools.product(("partial", "clear", "gap"), repeat=3):
                    events = [self.prefs(goal=goal, goals=goal, level=level)]
                    plans = {
                        f"{i:02d}": dict(catalog_id=f"{i:02d}", status="Planned")
                        for i in range(1, 39)
                    }
                    for i, grade in enumerate(grades):
                        result, _ = personalize(events, plans, None)
                        events.append(
                            dict(
                                kind="placement",
                                grade=grade,
                                id=str(i),
                                question=result["question"],
                            )
                        )
                    result, _ = personalize(events, plans, None)
                    self.assertEqual(len({a["topic"] for a in result["checks"]}), 3)
                    self.assertEqual(result["phase"], "placed")
        finally:
            sys.path.pop(0)
