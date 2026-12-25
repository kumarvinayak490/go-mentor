# Go Mentor · v1.0

A standalone Codex skill that helps you learn Go by writing and explaining your own programs. Start from your experience, choose a goal and practice with feedback on your actual code.

## Install

Use Python 3.9 or newer for the local tracker. Install Go to run exercises. From a dedicated practice directory, run:

```sh
mkdir -p .agents/skills
git clone https://github.com/kumarvinayak490/go-mentor.git .agents/skills/go-mentor
```

Open the practice directory in Codex and type **`$go-mentor init`**. For a user-wide installation clone into `~/.agents/skills/go-mentor` instead. Keep each learner's practice in a separate workspace.

## Your first session

Tell the mentor what you've programmed before, what you want to build and how you prefer to practice. For example:

> I know Python, want to build a Go API, and have 20 minutes a day. Let me try first.

Choose local tracking or chat-only practice. A short placement check adapts to your explanations and stops after at most three answers. Skip it if you prefer. The result is a provisional starting point. You can change it at any time.

| Goal | Example activities |
| --- | --- |
| Backend engineering | HTTP handlers, workers, caching |
| Interviews | Maps, sliding windows, linked lists |
| Competitive programming | Search, traversal, invariants |
| Cloud services | Cancellation, retries, graceful shutdown |
| Projects | Command-line tools, APIs, a custom milestone |
| General fluency | Strings, interfaces, testing, concurrency |

The roadmap selects from 38 exercise specifications. The mentor generates the problem, starter and tests when requested. Exercise numbers are stable identifiers, so the suggested order can differ from numerical order.

## Chat commands

- `goals`, `settings`, `placement`, `roadmap` change your plan. Choose guided, independent, interview or adaptive coaching, 5–180 minutes and 0–5 review questions.
- `create 01`, `guide`, `hint`, `dry-run`, `review` and `debug` work with actual submissions.
- `mock`, `challenge`, `teach-back` and `revise` test transfer and recall.
- `profile`, `progress`, `pause` and `continue` preserve context across sessions.

See the [command guide](references/commands.md), [teaching influences](references/teaching.md) and [assessment rubric](references/assessment.md).

## Data and testing

Local tracking creates mentoring/ and exercise FEEDBACK.md files in the practice workspace. Add these paths and .go-mentor-archives/ to that workspace's Git ignore rules before sharing. Reset previews the impact. Only an explicit confirmed reset clears active history after making a local unencrypted backup. Go code remains intact. The Python tracker uses the standard library and makes no network calls. Codex processes the context you share with it.

Run `python3 -B -m unittest discover -s tests -v` in this skill repository. Tests use temporary directories. For maintenance see the [records protocol](references/records.md).
