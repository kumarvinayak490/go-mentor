# Local records protocol

Run from the practice repository root. In the examples `$TRACKER` means the absolute path to this skill's `scripts/mentor.py`, or set `TRACKER=.agents/skills/go-mentor/scripts/mentor.py` in the same shell. The commands are local, with Python 3.9+ standard library only. Never put learner data inside the skill.

- `python3 -B "$TRACKER" status` reports local time, resume target, due item and drift, without writing. `validate` fails on drift.
- `python3 -B "$TRACKER" init` bootstraps missing local records and synchronizes existing ones. An optional `--start 19` focuses an explicitly chosen target. `sync` reconciles derived files. Never change targets just because a due item exists.
- `record` reads one JSON object or a list on stdin. Supply data via a quoted heredoc or safe argument handling. Use a distinct stable ID for each observation. Retrying the same event does not duplicate it. Send connected changes in one batch. Check the returned target, next step and updated files. Run `validate` after writes.

## Example records

Examples are illustrative. Never load them as observations. Replace all details with real evidence.

```sh
TRACKER=.agents/skills/go-mentor/scripts/mentor.py
python3 -B "$TRACKER" record <<'DATA'
{"id":"queue-setup-01","target":"drill/queue","kind":"created","summary":"Added a queue drill","next":"Read the requirements and predict the maximum occupancy."}
DATA
```

```json
{"id":"queue-prediction-01","target":"drill/queue","kind":"answer","concept":"Peak storage","question":"How many slots are occupied after taking two of five items?","answer":"Three, since two were removed.","summary":"Distinguished occupied slots from queue capacity.","reasoning":"Counted current contents after the reads.","support":0,"status":"independent","strength":"Tracked occupancy over time.","recall":"What changes if capacity doubles?","next":"Design a boundary case for an empty queue."}
```

```json
{"id":"queue-review-01","target":"drill/queue","kind":"review","summary":"Tests passed for the saved queue.","test":"go test -count=1 ./drills/queue","result":"pass","feedback":"Covered full and empty queues. A repeated wrap still needs checking.","strength":"Clear bounds checks.","risk":"Index wrap after repeated reuse.","next":"Question 1 of 2. Predict the index after a complete cycle."}
```

## Fields and timing

Every event takes `id` (letters, digits, dots, underscores or hyphens), `target` (string like 01, 19, http/users, drill/queue), `kind`, and `summary`. The tracker sets the local ISO date unless supplied for a verified historical import. Never log secrets, entire chats or learner source. Save concise answers, including a short quote only when important to the reasoning. Prefer an explicit unknown over invented reasoning.

| Kind | When and what to include |
|---|---|
| created | Immediately after scaffolding. Set next. No assessment. |
| focus, pause | Explicit change of target, pending question, or stop. Include next with the exact next action. For an unanswered question use pause and also copy the full prompt and count into question. This populates current.pending_question. On an answer, provide a new next action for the active target to clear it. |
| attempt | First substantive learner effort or a retry. Include approach, actual help and next. Does not certify a test. |
| answer, recall | Include question, answer and concept. Use recall for a retrieval attempt. Add reasoning if given, help, support and next. For a warm-up from another exercise, keep the active work in focus and use a separate pause if needed. |
| review | Saved version only. Require exact test, result (pass, fail, blocked or unverified), feedback, strength, risk and next. The tracker fingerprints Go files. Never record a setup failure as a learner review. |
| complete | Require a passing review of the same snapshot. Add focus for revision, plus next. A review is scheduled automatically if none exists. Use a second focus event for the next agreed exercise. |
| note, baseline | Record a corrected observation or historical prior practice. A prior review of a different version does not certify the current version. |

- Use `concept` consistently across tasks. Add `requires` for prerequisites, `strength`, `mistake` for observed errors, `hypothesis` for an unconfirmed pattern, `correction` for improvements and `recall` for a fresh retrieval prompt. Retire or confirm a hypothesis with `resolution` of retired or confirmed plus correction. Never erase the older evidence.
- `status` is a concept assessment, one of uncertain, developing, guided, independent, transfer, retained. Use `support` 0–7 from teaching.md. Independent, transfer and retained need support 0 with explicit reasoning. Retained additionally requires a recall on a later day after prior independent evidence.
- For a new weakness or completed task include `rating` of queue and `focus` describing the next check. A queue entry stays open until attempted. A completed due retrieval uses independent only with a correct unaided explanation, missed for an unsuccessful attempt or guided for substantial help. Each requires focus on a recall event. Use a matching concept status (independent, transfer or retained for an unaided success). The tracker advances intervals, or resets to tomorrow. Mere warm-ups and early repetition must not advance the revision schedule. A previously grouped review can be seeded individually with queue, due (ISO date), stage (0–5) and focus.
- If several questions are answered, capture each meaningful observation. Avoid counting the same attempt twice. The learner may correct the record. Add a dated correction. No edits to historical lines.

## Recovery and reset

`mentoring/evidence.jsonl` is the source of truth. Views are derived from the ledger, curriculum and local inventory. Preserve personal notes outside managed Markdown markers. When validation reports drift, inspect it and use sync for derived sections. If records predate this tracker, preserve originals and import only evidenced history before initialization. If a ledger is damaged, truncated or missing, stop writes and report the issue. Never silently clear history or guess results. Report missing files and ambiguous exercise numbers. A stale lock requires confirming no other session is writing before removing the empty lock directory.

`reset` lists affected records. Only after an explicit confirmed reset request run `reset --confirm` with optional `--start N`. This archives active records and project feedback under `.go-mentor-archives/`, verifies the backup, and starts with a blank learner profile, no assessments and no revision queue. It keeps existing prompts, code and tests. Do not repopulate learning history from source files, transcripts or backups. The next init uses the selected target, or defaults to the first available exercise. Explain that this is a reversible learning reset, not secure erasure. For independent fresh code offer a separate folder.
