"""Goal-aware placement and stable learner-facing exercise numbers."""

from collections import deque
from itertools import count
from pathlib import Path

TOPICS = {
    "go": [
        "You start with two tickets and sell one. What number should the program store now?",
        "A loop visits 0, 1 and 2. What sum does it accumulate starting from zero?",
        "What happens to a slice when a function modifies its first element through another slice sharing its storage?",
        "A Go function returns a value and an error. What determines whether the value is usable?",
        "When can an interface containing a nil pointer compare unequal to nil?",
        "How could you distinguish a leaked goroutine from high but bounded concurrency?",
    ],
    "dsa": [
        "Which number repeats in [2, 5, 2], and how did you spot it?",
        "How would you count the times a name appears in a list?",
        "How would you detect a duplicate in a list without comparing every pair?",
        "How would you find the first repeated ID in a stream, and how much memory might you need?",
        "How would you find the first occurrence of a value in a sorted slice with duplicates, and why does your search terminate?",
        "How could you keep the largest ten items of a stream without storing the stream? Explain the cost.",
    ],
    "backend": [
        "A form accepts zero as a price. How is a blank price different?",
        "What should an API do if the client sends a negative quantity?",
        "How would you test that a handler rejects malformed JSON before saving anything?",
        "A client leaves before an HTTP request finishes. Which work might continue, and why?",
        "How should a service handle a downstream timeout when it is unclear whether a write succeeded?",
        "How would you drain a busy server during shutdown while respecting a deadline?",
    ],
    "testing": [
        "What example would you use to check a program that doubles a number?",
        "What inputs would reveal a mistake at the minimum legal age of 18?",
        "Which cases would you test for a function returning the smallest item in a list?",
        "How would you test a clock-dependent function without sleeping?",
        "How would you test a retry loop without depending on wall-clock time?",
        "How would you reproduce a concurrency failure without relying on scheduling luck?",
    ],
    "concurrency": [
        "Two shoppers request the last item. What should the store guarantee?",
        "What might happen if two tasks both read a counter before either updates it?",
        "What happens to a send on an unbuffered channel when nobody receives?",
        "When is it safe to close a results channel shared by several producers?",
        "What can keep a worker blocked after cancellation, and how would you detect it?",
        "How would you bound in-flight work when downstream consumers can stall indefinitely?",
    ],
}


def topics(goals):
    interests = {
        "backend": "backend",
        "cloud": "concurrency",
        "interviews": "dsa",
        "competitive": "dsa",
        "dsa": "dsa",
        "projects": "testing",
        "general": "testing",
    }
    return list(
        dict.fromkeys(["go", *(interests[g] for g in goals), "testing", "concurrency"])
    )[:3]


def weave(base, goals, tracks, checks):
    # Teach prerequisites before the first specialization. Rotate remaining strands.
    intro = base.split()
    output = {}
    for k in intro:
        if k not in ("32", "35"):
            output[k] = "foundation"
    if not output and intro:
        output[intro[0]] = "foundation"
    lanes = {g: deque(tracks[g].split()) for g in goals}
    later = deque(k for k in intro if k not in output)
    if later:
        lanes["foundation"] = later
    for check in checks:
        if check["grade"] == "gap":
            for g in list(lanes):
                if g in goals and topics([g])[1] == check.get("topic"):
                    lanes = {g: lanes[g], **lanes}
                    break
    while any(lanes.values()):
        for g, lane in lanes.items():
            while lane and lane[0] in output:
                lane.popleft()
            if lane:
                output[lane.popleft()] = g
    return output


def assign(plans, slugs, paths, sequence):
    # Occupied numbers never move, even after reconfiguration or a reset.
    by_slug = {v: k for k, v in slugs.items()}
    pinned = {}
    reserved = set()
    for number, item in paths.items():
        if number.isdigit():
            reserved.add(number)
            slug = Path(item["path"]).name.split("_", 1)[1]
            if slug in by_slug:
                pinned.setdefault(by_slug[slug], number)
    slots = (f"{i:02d}" for i in count(1) if f"{i:02d}" not in reserved)
    mapping = {}
    for key in dict.fromkeys([*sequence, *plans]):
        mapping[key] = pinned[key] if key in pinned else next(slots)
    mapped = {
        n: dict(
            plans[k], catalog_id=k, slug=slugs[k], track=sequence.get(k, "optional")
        )
        for k, n in mapping.items()
    }
    return (
        dict(sorted(mapped.items(), key=lambda pair: int(pair[0]))),
        {n: slugs[k] for k, n in mapping.items()},
        mapping,
    )
