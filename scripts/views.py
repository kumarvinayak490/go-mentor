"""Markdown views. Keep user notes outside managed sections."""

import json

BEGIN = "<!-- go-mentor:start -->"
END = "<!-- go-mentor:end -->"


def cell(value):
    return (
        " ".join(str(value).split()).replace("|", "&#124;").replace("<!--", "&lt;!--")
    )


def table(labels, rows):
    def row(cols):
        return "| " + " | ".join(cell(c) for c in cols) + " |"

    return "\n".join([row(labels), row(["---"] * len(labels)), *(row(r) for r in rows)])


def current_text(state):
    current = state["current"]
    key = current["target"]
    t = state["targets"][key]
    command = "guide" if "path" in t else "create"
    if t["status"] == "Changed since review":
        command = "review"
    return f"**{key} · {t['title']}** — {t['status']}\n\n{current['next']}\n\nResume with `$go-mentor continue` or `$go-mentor {command} {key}`."


def linked(key, item):
    label = key + " " + item["title"]
    if "path" in item:
        return f"[{label}](../{item['path']}/{item['source']})"
    return label


def revision_rows(state):
    return sorted(state["queue"].items(), key=lambda kv: (kv[1]["due"], kv[0]))


def report(state, today):
    due = [{"target": k, **v} for k, v in revision_rows(state) if v["due"] <= today]
    key = state["current"]["target"]
    return {
        "local_date": today,
        "profile": state["profile"],
        "current": {**state["current"], **state["targets"][key]},
        "last_completed": state["last_completed"],
        "next_due": due[:1],
        "due_count": len(due),
        "observations": state["observations"],
        "folders": sum("path" in t for t in state["targets"].values()),
    }


def render(state, events):
    yield "state.json", json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    targets = state["targets"]
    queue = state["queue"]
    profile = state["profile"]
    overview = "Use `$go-mentor goals` to personalize your practice."
    if "goal" in profile:
        overview = f"**{cell(profile['objective'])}** · {', '.join(profile['goals'])} · {profile['style']} · {profile['minutes']} min · up to {profile['limit']} follow-ups.\n\nPlacement · {profile['phase']} · {len(profile['checks'])} checks. Self-reported starting point · {profile['level']}."
        if profile.get("question"):
            overview += "\n\nNext diagnostic · " + profile["question"]
    route = profile.get("route", [])
    path_text = overview
    if route:
        path_text += "\n\n## Recommended sequence\n\n" + table(
            ["Track", "Activity", "Check", "Status"],
            (
                [
                    targets[k].get("track", "practice"),
                    linked(k, targets[k]),
                    targets[k]["check"],
                    targets[k]["status"],
                ]
                for k in route
            ),
        )
        if profile["up_next"]:
            path_text += "\n\nUp next · " + ", ".join(profile["up_next"])
    progress = []
    roadmap = []
    for key, item in targets.items():
        label = linked(key, item)
        roadmap.append([label, item["goal"], item["check"], item["status"]])
        if "path" not in item:
            continue
        evidence = item.get("evidence", "—")
        if item.get("review"):
            evidence += f" · [Review](../{item['path']}/FEEDBACK.md)"
        progress.append(
            [label, item["status"], evidence, queue.get(key, {}).get("due", "—")]
        )
    rows = []
    for e in events:
        if e["kind"] in ("baseline", "note", "focus", "created", "configure"):
            continue
        help_used = e.get("help", "—")
        if "support" in e:
            help_used = f"L{e['support']} · {help_used}"
        rows.append(
            [
                e["date"],
                e["target"] + " " + e["kind"],
                e["summary"],
                help_used,
                e.get("reasoning", e.get("result", "—")),
                e.get("next", "—"),
            ]
        )
    yield (
        "LEARNING_PROGRESS.md",
        "\n\n".join(
            [
                "# Learning progress",
                "## Resume here",
                current_text(state),
                "## Exercise tracker",
                "Prior practice describes historical evidence. Created means a folder exists without a current assessment. A passing review covers only the tested version.",
                table(["Exercise", "Status", "Evidence", "Revision"], progress),
                "## Session log",
                table(
                    [
                        "Date",
                        "Activity",
                        "Observation",
                        "Support",
                        "Verification or reasoning",
                        "Next",
                    ],
                    rows,
                ),
            ]
        ),
    )
    yield (
        "ROADMAP.md",
        "# Go roadmap\n\n"
        + path_text
        + "\n\n## Full catalog\n\nUse acceptance tests before coding. Explain one failure scenario afterward.\n\n"
        + table(["Exercise", "Goal", "Check", "Status"], roadmap),
    )
    yield (
        "REVISION.md",
        "# Revision queue\n\n"
        + table(
            ["Due", "Drill", "Focus", "Stage"],
            (
                [v["due"], key, v["focus"], v["stage"]]
                for key, v in revision_rows(state)
            ),
        )
        + """

Use a blank editor before looking at earlier work. Pick one due drill per session. A due date stays open until attempted. Independent recall with explanation advances by one stage at 1, 3, 7, 14 and 30 days from the attempt. Later spot checks repeat every 30 days. Missed or heavily guided attempts restart at stage 0, due tomorrow.
""",
    )
    yield (
        "MISTAKES.md",
        "# Mistakes and recall questions\n\nHistorical observations may have been resolved. Use the question before opening the note.\n\n"
        + table(
            ["Date", "Drill", "Recall question", "Observed or corrected", "Event"],
            (
                [
                    e["date"],
                    e["target"],
                    e.get("recall", e.get("question", "—")),
                    e.get("mistake") or e.get("correction") or e["summary"],
                    e["id"],
                ]
                for e in events
                if "mistake" in e or "correction" in e or "recall" in e
            ),
        ),
    )
    concepts = state["concepts"]
    yield (
        "KNOWLEDGE_MAP.md",
        "# Knowledge map\n\n"
        + table(
            [
                "Concept",
                "Builds on",
                "Latest evidence",
                "Last exercise",
                "Recall prompt",
            ],
            (
                [
                    k,
                    c.get("requires", "—"),
                    c["status"],
                    c["target"],
                    c.get("recall", "—"),
                ]
                for k, c in concepts.items()
            ),
        ),
    )
    sections = [
        "# Learner profile",
        overview,
        "Challenge questionable reasoning. Open with one short recall when evidence is available. Keep meaningful answers, reasoning and support. Use the configured review limit.",
        "## Current evidence",
        table(
            ["Concept", "Observation", "Evidence", "Event"],
            (
                [k, c["summary"], c["status"], c["events"][-1]]
                for k, c in concepts.items()
            ),
        ),
    ]
    for field, title in [
        ("strength", "Demonstrated strengths"),
        ("hypothesis", "Possibilities to check"),
        ("correction", "Corrections and progress"),
    ]:
        sections.append("## " + title)
        sections.append(
            "\n".join(
                f"- **{k}** · {c[field]} ({c[field + '_event']})"
                for k, c in concepts.items()
                if field in c
                and (
                    field != "hypothesis" or c["status"] not in ("retained", "transfer")
                )
            )
            or "No observations yet."
        )
    yield "LEARNER_PROFILE.md", "\n\n".join(sections)
    sessions = {}
    for e in events:
        if e["kind"] in ("baseline", "note", "created", "focus"):
            continue
        lines = sessions.setdefault(e["date"], ["# Session notes · " + e["date"]])
        lines.append(f"## {e['target']} · {e['kind']} · {e['id']}")
        lines.append(e["summary"])
        for field in (
            "concept",
            "question",
            "answer",
            "reasoning",
            "support",
            "help",
            "test",
            "result",
            "next",
        ):
            if field in e:
                lines.append(f"**{field.capitalize()}** · {e[field]}")
    for day, lines in sessions.items():
        yield "sessions/" + day + ".md", "\n\n".join(lines)


def feedback_entry(e):
    return "\n\n".join(
        [
            f"## {e['date']} · Review · {e['id']}",
            f"`{e['test']}` — {e['result']}",
            e["feedback"],
            "**Worked well** · " + e["strength"],
            "**Check** · " + e["risk"],
            "**Next** · " + e["next"],
        ]
    )


def section(old, body, feedback=False):
    block = BEGIN + "\n" + body.strip() + "\n" + END
    if BEGIN in old or END in old:
        if (
            old.count(BEGIN) != 1
            or old.count(END) != 1
            or old.index(BEGIN) > old.index(END)
        ):
            raise ValueError(
                "Damaged managed block. Preserve and repair its boundaries before syncing."
            )
        return old[: old.index(BEGIN)] + block + old[old.index(END) + len(END) :]
    if feedback:
        return old.rstrip() + "\n\n" + block + "\n"
    appendix = "\n## Preserved notes\n\n" + old if old.strip() else ""
    return block + "\n" + appendix
