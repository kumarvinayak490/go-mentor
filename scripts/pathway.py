"""Deterministic routing. The mentor assesses free-text reasoning."""

from journey import TOPICS, topics, weave

LEVELS = {"new": 0, "beginner": 1, "switching": 2, "intermediate": 3, "advanced": 4}
TRACKS = {
    "dsa": "04 08 09 10 11 36 37 27",
    "backend": "33 13 14 16 15 18 19 24 25 20 21 17 23",
    "interviews": "01 04 07 08 09 10 11 36 37 27 13 14 16 19",
    "competitive": "05 06 01 09 36 10 08 37 27",
    "cloud": "33 13 14 15 16 19 22 24 25 26 23",
    "projects": "34 33 38 13 20 21 25",
    "general": "02 03 04 11 34 33 13 14 16 15 19 38",
}
STYLES = ("guided", "independent", "interview", "adaptive")
BASE = ["28 29 30 31 32 35", "29 30 31 32 35", "30 31 32 35", "31 32 35", "35", ""]
BANK = [
    [
        "Start at 2 and add 3 twice. What is the final value and how did you get it?",
        "Which values does a counter visit if it starts at 0 and stops before 3?",
    ],
    [
        "In Go, what does a loop with i := 1, i < 4 and i++ add up to if it sums i?",
        "What changes if that loop starts at 0 and adds 2 to i each time until i reaches 5?",
    ],
    [
        "How can a Go map distinguish a missing key from a stored zero?",
        "If two slices share storage, what might a write to one change in the other?",
    ],
    [
        "A function returns a value and an error. How should the caller decide whether to use the value?",
        "How would you test a parser that must accept zero and reject missing input?",
    ],
    [
        "A service depends on a clock. How could you test expiry without sleeping?",
        "What happens if a typed nil pointer is stored inside a Go interface and compared with nil?",
    ],
    [
        "A client abandons a streaming request. What might keep the producer alive?",
        "How would you test two simultaneous writes to a cache and what could the test miss?",
    ],
]
GOAL_QUESTIONS = {
    "competitive": "How would you avoid revisiting nodes in a cyclic graph, and what storage would it cost?",
    "interviews": "How would you justify a binary search boundary when keys repeat?",
    "projects": "How would you keep a partial file write from destroying the previous saved version?",
    "general": "How would you isolate time and filesystem dependencies for tests?",
    "cloud": "What can go wrong when retrying a timed-out write?",
    "backend": "A client abandons a streaming request. What might keep the producer alive?",
}


def personalize(events, plans, current):
    prefs = None
    phase = None
    any_prior = False
    goals = []
    modern = False
    topic = None
    question = None
    answers = []
    for e in events:
        if e["kind"] == "configure":
            prefs = {
                k: e[k]
                for k in (
                    "level",
                    "goal",
                    "style",
                    "minutes",
                    "limit",
                    "objective",
                    "assessment",
                )
            }
            if (
                prefs["level"] not in LEVELS
                or prefs["goal"] not in TRACKS
                or prefs["style"] not in STYLES
            ):
                raise ValueError("Unknown level, goal or style")
            if not 5 <= prefs["minutes"] <= 180 or not 0 <= prefs["limit"] <= 5:
                raise ValueError("Use 5–180 minutes and 0–5 follow-ups")
            goals = [g.strip() for g in e.get("goals", prefs["goal"]).split(",")]
            if (
                goals[0] != prefs["goal"]
                or len(set(goals)) != len(goals)
                or any(g not in TRACKS for g in goals)
            ):
                raise ValueError("Use distinct supported goals with primary goal first")
            mode = prefs["assessment"]
            if mode != "keep":
                modern = "goals" in e
            elif any_prior and "goals" in e and phase != "assessing":
                modern = True
            prefs["goals"] = goals
            if mode == "start":
                answers = []
                rank = LEVELS[prefs["level"]]
                phase = "assessing"
            elif mode == "skip":
                answers = []
                rank = LEVELS[prefs["level"]]
                phase = "skipped"
            elif mode != "keep" or not any_prior:
                raise ValueError("Configure first with start or skip")
            any_prior = True
        elif e["kind"] == "placement":
            if not prefs or phase != "assessing" or e["question"] != question:
                raise ValueError("Placement prompt is stale or missing")
            grade = e["grade"]
            if grade not in ("clear", "partial", "gap"):
                raise ValueError("Use clear, partial or gap")
            answers.append({"rank": rank, "grade": grade, "id": e["id"]})
            if modern:
                answers[-1]["topic"] = topic
            rank = max(0, min(5, rank + {"clear": 1, "partial": 0, "gap": -1}[grade]))
            if len(answers) == 3 or not modern and grade == "gap" and rank == 0:
                phase = "placed"
        if prefs and phase == "assessing":
            if modern:
                topic = next(
                    t
                    for t in topics(goals)
                    if t not in {a.get("topic") for a in answers}
                )
                question = TOPICS[topic][rank]
                continue
            pool = BANK[rank]
            used = sum(a["rank"] == rank for a in answers)
            question = (
                GOAL_QUESTIONS[prefs["goal"]]
                if rank == 5 and not used
                else pool[used]
                if used < len(pool)
                else "Give a different example of the same concept and explain its boundary."
            )
    if not prefs:
        return {
            "phase": "returning"
            if any(e["kind"] not in ("focus", "pause", "created") for e in events)
            else "new"
        }, current
    if modern:
        # Placement should not skip an entire foundation on three short answers.
        entry = min(rank, LEVELS[prefs["level"]] + 1)
        selection = weave(BASE[entry], goals, TRACKS, answers)
        if plans is None:
            return selection
        by_catalog = {v["catalog_id"]: k for k, v in plans.items() if "catalog_id" in v}
        route = sorted((by_catalog[k] for k in selection), key=int)
        prefs["numbering"] = "personal"
    else:
        if plans is None:
            return None
        route = (BASE[rank] + " " + TRACKS[prefs["goal"]]).split()
    pending = [k for k in route if plans[k]["status"] != "Completed"]
    repair = [
        k
        for k in pending
        if plans[k]["status"] in ("Needs correction", "Changed since review")
    ]
    pending = repair + [k for k in pending if k not in repair]
    result = dict(prefs, phase=phase, checks=answers, route=route, up_next=pending[:3])
    if phase == "assessing":
        result["question"] = question
        if modern:
            result["topic"] = topic
    elif pending and not current:
        key = pending[0]
        current = dict(
            target=key,
            next="Open the prompt and propose an approach."
            if "path" in plans[key]
            else "Create the recommended exercise when ready.",
        )
    return result, current
