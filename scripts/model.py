"""Rebuild the current plan from local files and dated observations. No writes here."""

from pathway import personalize
from journey import assign
import csv
import hashlib
import re
from datetime import date, timedelta
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "assets/roadmap.tsv"
INTERVALS = (1, 3, 7, 14, 30)
KINDS = {
    "configure",
    "placement",
    "baseline",
    "created",
    "focus",
    "attempt",
    "answer",
    "review",
    "complete",
    "recall",
    "pause",
    "note",
}
RATINGS = {"queue", "independent", "missed", "guided"}
FIELDS = set(
    """id date target kind summary concept question answer reasoning help support
test result code feedback strength risk mistake hypothesis correction recall next
rating due stage focus status requires resolution group goals level goal style minutes limit objective assessment grade""".split()
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(root):
    items = {}
    for parent, prefix in (
        ("exercises", ""),
        ("http-development", "http/"),
        ("drills", "drill/"),
    ):
        folder = root / parent
        if not folder.exists():
            continue
        require(not folder.is_symlink(), f"Refusing linked folder {folder}")
        for p in sorted(folder.iterdir()):
            if not p.is_dir() or p.name.startswith("."):
                continue
            require(not p.is_symlink(), f"Refusing linked project {p}")
            if prefix:
                key = prefix + p.name
                source = "main.go" if prefix == "http/" else "practice.go"
            else:
                match = re.fullmatch(r"(\d+)_(.+)", p.name)
                require(match, f"Expected NN_topic folder, found {p}")
                key = f"{int(match[1]):02d}"
                source = "practice.go"
            require(key not in items, f"Duplicate target {key}")
            require(re.fullmatch(r"[\w-]+", p.name), f"Unexpected folder name {p.name}")
            require(
                (p / source).is_file() and any(p.glob("*_test.go")),
                f"Missing {source} or tests in {p}",
            )
            require(not (p / "FEEDBACK.md").is_symlink(), f"Linked feedback in {p}")
            items[key] = {"path": p.relative_to(root).as_posix(), "source": source}
    return items


def fingerprint(folder):
    """Identify the source and test snapshot. No copies of learner code in the ledger."""
    h = hashlib.sha256()
    for path in sorted(folder.rglob("*.go")):
        require(not path.is_symlink(), f"Linked Go source {path}")
        h.update(path.relative_to(folder).as_posix().encode() + b"\0")
        h.update(path.read_bytes() + b"\0")
    return h.hexdigest()


def validate_event(e):
    require(isinstance(e, dict), "Each observation must be a JSON object")
    require(not set(e) - FIELDS, f"Unknown fields {set(e) - FIELDS}")
    for k in ("id", "date", "target", "kind", "summary"):
        require(k in e, f"Missing {k}")
    for k, v in e.items():
        if k in ("minutes", "limit"):
            require(type(v) is int, "Expected integer")
        elif k in ("support", "stage"):
            require(
                type(v) is int and 0 <= v <= (7 if k == "support" else 5),
                f"Invalid {k}",
            )
        else:
            require(
                isinstance(v, str) and v.strip(), f"Expected non-empty text for {k}"
            )
    require(re.fullmatch(r"[\w.-]+", e["id"]), "Use a short, stable event ID")
    require(e["kind"] in KINDS, "Unknown event kind")
    require(
        re.fullmatch(r"\d{2,}|(?:http|drill)/[\w-]+", e["target"]),
        "Use 01, 19, http/users or drill/name",
    )
    date.fromisoformat(e["date"])
    if "result" in e:
        require(
            e["result"] in ("pass", "fail", "blocked", "unverified"), "Invalid result"
        )
    if e["kind"] == "placement":
        require(
            all(k in e for k in ("answer", "question", "grade", "reasoning")),
            "Include answer, question, grade, reasoning",
        )
    if e["kind"] == "review":
        for k in ("test", "result", "feedback", "strength", "risk", "next", "code"):
            require(k in e, f"Saved reviews require {k}")
    if e["kind"] in ("answer", "recall"):
        for k in ("question", "answer", "concept"):
            require(k in e, f"Record {k} for {e['kind']}")
    if e["kind"] in ("created", "focus", "pause"):
        require("next" in e, "Give the next action")
    if "resolution" in e:
        require(
            e["resolution"] in ("retired", "confirmed")
            and "concept" in e
            and "correction" in e,
            "Explain the resolution",
        )
    if "status" in e:
        require(
            e["status"]
            in (
                "developing",
                "guided",
                "independent",
                "transfer",
                "retained",
                "uncertain",
            ),
            "Invalid concept status",
        )
        require("concept" in e, "Give a concept")
        if e["status"] in ("independent", "transfer", "retained"):
            require(
                "reasoning" in e and e.get("support") == 0,
                "Independent evidence needs reasoning and zero hints",
            )
    if "rating" in e:
        require(
            e["rating"] in RATINGS and "focus" in e,
            "Provide a revision rating and focus",
        )
        if e["rating"] != "queue":
            require(e["kind"] == "recall", "Score only a retrieval attempt")
        if e["rating"] == "independent":
            require(
                e["kind"] == "recall"
                and e.get("support") == 0
                and "reasoning" in e
                and e.get("status") in ("independent", "transfer", "retained"),
                "Advance only after unaided recall with explanation",
            )
    if "due" in e or "stage" in e or "group" in e:
        require(
            e.get("rating") == "queue" and "due" in e,
            "Explicit dates are only for seeding a review",
        )
        date.fromisoformat(e["due"])


def update_queue(queue, e):
    """One open review per exercise. Unrelated practice never postpones it."""
    key = e["target"]
    old = queue.get(key, {})
    rating = e["rating"]
    if old and rating == "independent":
        require(old["due"] <= e["date"], "Early recall cannot advance the schedule")
    if old.get("group") and rating != "queue":
        for other in queue.values():
            if other.get("group") == old["group"] and other["due"] <= e["date"]:
                other["due"] = (
                    date.fromisoformat(e["date"]) + timedelta(days=1)
                ).isoformat()
    if rating == "queue" and old:
        return
    stage = (
        min(5, old.get("stage", 0) + 1)
        if rating == "independent"
        else e.get("stage", 0)
    )
    interval = INTERVALS[max(0, stage - 1)]
    due = date.fromisoformat(e["date"]) + timedelta(days=interval)
    queue[key] = {
        "due": e.get("due", due.isoformat()),
        "stage": stage,
        "focus": e["focus"],
    }
    if e.get("group"):
        queue[key]["group"] = e["group"]


def build(root, events):
    paths = inventory(root)
    plans = {}
    slugs = {}
    with CATALOG.open(encoding="utf-8") as f:
        for key, title, goal, check, slug in csv.reader(f, delimiter="\t"):
            slugs[key] = slug
            plans[key] = dict(title=title, goal=goal, check=check, status="Planned")
    for e in events:
        validate_event(e)
    if any("goals" in e for e in events):
        selection = personalize(events, None, None)
        if selection:
            plans, slugs, _ = assign(plans, slugs, paths, selection)
    for key, entry in paths.items():
        name = Path(entry["path"]).name
        label = re.sub(r"^\d+_", "", name).replace("_", " ").capitalize()
        if key not in plans or (key.isdigit() and name.split("_", 1)[-1] != slugs[key]):
            plans[key] = dict(title=label, goal="See prompt", check="Focused tests")
        plans[key].update(entry, status="Created")
    queue, concepts, ids = {}, {}, set()
    current = None
    last = None
    for e in events:
        key, kind = e["target"], e["kind"]
        require(e["id"] not in ids, f"Duplicate event {e['id']}")
        ids.add(e["id"])
        require(key in plans, f"Unknown target {key}. Restore its folder.")
        if kind in ("configure", "placement"):
            continue
        item = plans[key]
        if kind not in ("focus", "pause", "note", "baseline"):
            require(key in paths, f"Missing folder for recorded work {key}")
        if kind == "baseline":
            item["status"] = "Prior practice"
        if kind == "attempt":
            item["status"] = "In progress"
            item.pop("result", None)
        if kind == "review":
            result = e["result"]
            item.update(
                status={"pass": "Tests passed", "fail": "Needs correction"}.get(
                    result, "Unverified"
                ),
                review=e["id"],
                snapshot=e["code"],
                result=result,
            )
        if kind == "complete":
            require(
                item.get("result") == "pass" and item.get("snapshot") == e.get("code"),
                f"Completion needs a passing review on the same saved code for {key}",
            )
            require(
                "next" in e and "focus" in e,
                "Completion requires a next step and revision focus",
            )
            if "rating" not in e:
                update_queue(queue, {**e, "rating": "queue"})
            item["status"] = "Completed"
            last = key
        if kind not in ("focus", "pause", "note", "created", "answer", "recall"):
            item["evidence"] = e["summary"]
        if "next" in e and (
            key == (current or {}).get("target")
            or current is None
            or kind in ("created", "focus", "pause", "attempt", "review", "complete")
        ):
            current = {"target": key, "next": e["next"]}
            if kind == "pause" and "question" in e:
                current["pending_question"] = e["question"]
        if "rating" in e:
            update_queue(queue, e)
        if "concept" in e:
            c = concepts.setdefault(e["concept"], {"status": "uncertain", "events": []})
            c["events"].append(e["id"])
            if e.get("resolution"):
                c.pop("hypothesis", None)
            if e.get("status") == "retained":
                require(
                    e["kind"] == "recall"
                    and c.get("unaided", "9999-12-31") < e["date"],
                    "Retention needs earlier unaided evidence on a different day",
                )
            if e.get("status") in ("independent", "transfer", "retained"):
                c["unaided"] = e["date"]
                if e["status"] in ("transfer", "retained"):
                    c.pop("hypothesis", None)
            if "status" in e:
                c["status"] = e["status"]
            for field in (
                "requires",
                "recall",
                "strength",
                "hypothesis",
                "correction",
                "mistake",
            ):
                if field in e:
                    c[field] = e[field]
                    c[field + "_event"] = e["id"]
            c["target"] = key
            c["summary"] = e["summary"]
    for item in plans.values():
        if item.get("result") and item["snapshot"] != fingerprint(root / item["path"]):
            item["status"] = "Changed since review"
    profile, current = personalize(events, plans, current)
    if not current:
        key = next(iter(paths), "01")
        current = {
            "target": key,
            "next": "Read the prompt and propose an approach."
            if paths
            else "Create the first exercise or choose a topic.",
        }
    if plans[current["target"]]["status"] == "Changed since review":
        current.pop("pending_question", None)
        current["next"] = (
            "Review the changed code before relying on prior test results."
        )
    return {
        "version": 1,
        "profile": profile,
        "events": len(events),
        "observations": sum(
            e["kind"]
            not in {"created", "focus", "pause", "note", "configure", "placement"}
            for e in events
        ),
        "current": current,
        "last_completed": last,
        "targets": plans,
        "concepts": concepts,
        "queue": queue,
    }
