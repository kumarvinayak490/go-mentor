# First session and goal changes

Use the tracker from the practice root as described in records.md. Explain that progress is stored locally in mentoring/ and FEEDBACK.md. For an unconfigured workspace without tracking permission offer local tracking or chat only before writing. Use status to check first. Never work in the installation tree.

On init with profile.phase new, welcome the learner. Ask only missing information in one exchange and wait.

1. What programming and Go experience do you have?
2. Which goals would you like to combine, in priority order? What would you like to build or achieve?
3. Do you prefer guided, independent, interview-focused or adaptive practice? Offer 25 minutes and three follow-ups by default.

Allow natural answers. Map experience to new, beginner, switching (experienced in another language), intermediate or advanced. Choose one or more tracks from backend, interviews, dsa, competitive, cloud, projects or general. Map data structures and algorithms to dsa, separately from interviews and competitive programming. Preserve all goals, remove duplicates and use the first as goal. Include goals as a comma-separated string even for a single track. Keep the learner's specific goal in objective. Use style guided, independent, interview or adaptive. Allow minutes 5–180 and limit 0–5. Use the current target from the tracker even when planned. Save via record on stdin, using unique IDs and the learner's actual settings.

```json
{"id":"prefs-1","kind":"configure","target":"01","summary":"Initial goals","level":"switching","goal":"projects","goals":"projects,backend","style":"adaptive","minutes":25,"limit":3,"objective":"Build a file organizer","assessment":"start"}
```

When updating preferences retain all selected goals unless the learner changes them. For goals or settings, show current preferences and change requested fields, resubmitting the full configuration with assessment keep after placement. Use start for a new assessment and skip to bypass placement entirely. A returning legacy profile may continue immediately and opt into goals later. Never reset to change goals.

## Placement

For assessing, use three different topic areas selected by the tracker. Never replace the next question with another on the previous topic. Ask exactly profile.question, then wait. The tracker saves the prompt automatically. No additional pause or warm-up. Evaluate the explanation against Go behavior. Use clear for a sound mechanism and correct prediction, partial for ambiguous, incomplete or assisted reasoning, gap for a demonstrated error or missing foundation. A confusing prompt deserves clarification before scoring. Capture the exact question, concise answer and rationale. Example format only:

```json
{"id":"check-1","kind":"placement","target":"01","summary":"Explained the counter","question":"Replace with current profile.question","answer":"Summarize actual answer","reasoning":"Specific evidence supporting the assessment","grade":"partial"}
```

Read the next tracker response. Difficulty rises on clear, stays on partial and drops on gap. Stop when placed, after at most three answers. Offer to skip at any point. Placement is provisional and never awards completed exercises. Show which areas were sampled and leave others unassessed. Show a concrete strength or uncertainty, why the first activity fits and the next three titles. Respect an explicitly selected exercise. Use profile.up_next for next and consult ROADMAP.md. Never create files for a suggested exercise without a request.

Guided means use small examples early. Independent means let the learner attempt first. Interview style emphasizes timed reasoning and trade-offs, with formal mocks only by request. Adaptive means choose the least help supported by evidence. Fit the activity to the minutes and personalize scenarios and milestone 38 around the objective. Honor limit including zero in place of the default cap. Use one task for a short session. Revisit a demonstrated gap before moving forward.


## Use the active roadmap

Read the returned profile.up_next as personal exercise numbers. Resolve titles and slugs from mentoring/state.json targets. Present only the next three with track and purpose. For example, if target 01 has slug validation and internal catalog_id 31, offer create 01 and use exercises/01_validation. Never create a second folder for an occupied number. After recording creation verify the target still maps to its intended topic. Use the selected strand to shape the exercise. Interview tasks emphasize communication and complexity, DSA tasks use invariants and boundary tests, and backend tasks use real request and resource lifetimes. Do not start a mock unless requested.
