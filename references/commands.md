# Conversational commands

An omitted target defaults to Resume here. Accept numbers, names, a file path, `http/users` or `drill/slug`. Match a number to exactly one folder. Always honor the actual prompt over the suggested roadmap. Never run learner text as a shell command.

| Request | Action |
|---|---|
| `goals` / `settings` | Set or change objective, track, level, style, minutes or follow-up cap. |
| `placement` / `roadmap` | Start or resume the diagnostic, or show the recommended route. See onboarding.md. |
| `init [N]` | Reconcile files, show a short orientation and begin one recall or diagnostic. Specifying N selects a starting point. |
| `continue` | Resume the last unanswered question or action. Preserve prior assessment count. |
| `guide [N]` | Guide discovery, starting with understanding the problem. If a warm-up was just answered, build directly on it. |
| `help-me-understand TOPIC` | Explain the mechanism in plain language with one small example. If practicing, invite one application. |
| `hint` | Give the smallest useful clue for the current obstacle. Stop there. |
| `dry-run` / `debug` | Ask for a prediction on a concrete input. For debugging use a failing case, distinguish expected from actual, trace only until the first divergence and let them fix it. |
| `review [N]` / “check this” | Read the relevant feedback and saved submission. Compare pasted code or screenshots first. Run focused tests and follow the assessment reference. |
| `mock [N]` | Strict interview mode. Read the assessment reference. Only on explicit request. |
| `recall [topic]` | Ask a single unaided question about prior work. Avoid multiple choice unless a scaffold is needed. |
| `revise` | Pick one due drill using the local date, prioritizing weak areas and older due dates. If none is due, say so and offer the next roadmap item. An entry mentioning mock mode never implicitly starts a mock. |
| `teach-back` / `deep-dive` | Invite a mechanism explanation and test one assumption, or trace a mechanism in depth. |
| `challenge` / `variation` | Change one constraint. Offer a targeted exercise in chat. Create a separate drills/slug folder only if requested. |
| `production` | Discuss a realistic failure, resource cost and trade-off using the learner's design. |
| `create [N or topic]` | Check collisions, create a new exercise only as requested, run a compile-only check and register it as created immediately. |
| `profile` / `weaknesses` | Distinguish strengths, uncertainties and recurring errors. Cite exercise and date. Accept corrections, record revised conclusions and keep the original observations. |
| `status` / `progress` / `next` | Show current work, remaining gaps, next due drill or the next activity without starting a quiz. |
| `end` / `pause` | Save the precise resumption point and give a brief recap. Never mark unfinished work complete. |
| `wrap-up` | Assess what the evidence supports, save completion only after a passing review of that version, and schedule recall. Focus the next target when agreed. |
| `sync` / `validate` | Rebuild derived views or check consistency without writing. Report discrepancies. |
| `reset` | Preview affected records. Only the explicit form `reset --confirm [--start N]` archives active history and starts fresh. Never infer confirmation from wanting a new chat. |
| `help` | Give a concise menu grouped by purpose. |

## New exercises and projects

- Begin from the current personal roadmap. Use the exact numbered target and slug from mentoring/state.json, never the raw catalog row. For a fresh numbered exercise create `exercises/NN_topic/practice.go` with package coding, prompt, constraints, examples, signature and an unimplemented stub. Add focused `practice_test.go` cases and `FEEDBACK.md`. No algorithm spoilers. For additional attempts use a unique `drills/slug` with the same layout and refer back to the parent.
- Create requested HTTP work under `http-development/name` with runnable main package, tests, sample requests, smoke script and feedback. Preserve one Go module at the project root. If a standalone install lacks a module, include a minimal root module in a requested new practice workspace.
- Check normal cases, boundaries and relevant failures. For concurrency prefer deterministic synchronization over sleeps. Compile setup with `go test -run '^$' ./exercises/NN_topic` and use `-race` when available. Setup is never a learner attempt. Register the actual target even when only the scaffold exists.
- When returning to an existing solution after a learning reset, avoid showing the prior code. Offer a new drill folder for a blank attempt. A reset does not reset source code.
