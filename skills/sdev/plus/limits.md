# Plus — the limit guard

On a subscription plan a run can hit the 5-hour or the weekly limit in the middle of a wave. The session then stops with whatever was in flight: half-written tickets are lost and paid for twice, and the dashboard keeps ticking. The guard holds the next launch back **before** it would run past the limit — at a clean boundary, everything landed — and, for the 5-hour limit, carries on by itself after the reset.

## 1. The numbers

`get_usage` of the Claude desktop app — `mcp__ccd_session_mgmt__get_usage`, no arguments. When it is listed as deferred, load it once with ToolSearch (`select:mcp__ccd_session_mgmt__get_usage`) at preflight, or at a resume. It returns `plan.windows` — «5-hour limit», «Weekly · all models» and any per-model weekly window — each with `percentUsed` and `resetsAt` (UTC).

- **`plan.status` is `not_applicable`** (an API key, no plan limits) → the guard is off for the run. Nothing is said.
- **No such tool** (Claude Code in a terminal), or **`unavailable`** twice in a row → the guard is off. One line in the opening block: «Лимиты не видны — паузы перед лимитом не будет. Если сборка упрётся в лимит, после сброса напиши `/sdev`: она продолжится с того же места.»

## 2. When to read

**A checkpoint is every message that launches subagents**: a wave of executors, a point review (in the background, right after its ticket's commit), a repair or a retry, `F1`, the whole-branch review, the blind checker, the Phase 8 agents. And once at preflight or resume, for the opening block.

**The reading rides in the launch message itself** — `get_usage` beside the `ap.py` call and the Agent calls, in the same message. One event stays one message; the reading is taken before the launch spends anything, so it is the baseline for the next decision. A separate message for the reading only when the margin is thin (§3).

## 3. The decision

- `R` — the 5-hour `percentUsed` of the last reading; `UW` — the highest weekly `percentUsed` that applies to the models this run uses.
- `E` — what one launch message costs: **the largest rise of the 5-hour reading between two consecutive readings in this run** (each pair brackets one launch and whatever ran in the background meanwhile). A pair with different `resetsAt` measures nothing — skip it. Until a rise is measured, and after a compaction: `E = 25`; before the single executor of a T0 run — one context builds the whole spec — `E = 40`. These are first guesses; measured rises replace them.
- `B` — `E/2` for every point review still running in the background: it spends while you decide.

| Before a launch | Do |
|---|---|
| `R + 2E + B < 95` — the launch since `R` and this one both fit | launch, the fresh reading riding along |
| otherwise | this message only lands — commit, `done`, `ap.py` — with a fresh reading; the next message decides on `U5 + E + B < 95`: launch, or pause (§4) |
| `UW ≥ 95` | stop until the weekly reset — §4, no automatic resume |

Append the reading to the one plain line the user gets after each ticket: «Бот принимает заявки — 3 из 8 готово · лимит 5 ч: 62%». In the opening block: «Лимиты: 5 ч — 51% (сброс в 00:59), неделя — 38%». Local time: `date -d "<resetsAt>" +%H:%M`.

## 4. The pause

1. Land what has returned, as usual — `done`, commit.
2. **Point reviews still running are not stopped**: they read a commit and write nothing. One that returns during the pause is landed as usual — `ticket NN done`, `add concerns`; its `BLOCKING` lines wait for the resume, because a repair is a launch.
3. `python3 .autopilot/ap.py ask stop --note "пауза до HH:MM — лимит 5 ч: NN%"` (weekly: «до <дата> — недельный лимит: NN%»). The dashboard says «Ждём», and its clocks stop.
4. One message to the user, nothing more:
   - 5-hour: «Пауза: лимит на 5 часов израсходован на NN%, следующий шаг в него не уложится. Сброс в HH:MM — продолжу сам, если приложение будет открыто. Если закроешь его — после сброса напиши `/sdev`.»
   - weekly: «Стоп: недельный лимит — NN%, сброс <дата, время>. Тогда напиши `/sdev` — сборка продолжится с этого места.»
5. **5-hour only — the automatic resume.** In the same message, Bash with `run_in_background: true`:

   ```bash
   T=$(( $(date -d "<resetsAt>" +%s) + 120 )); until [ "$(date +%s)" -ge "$T" ]; do sleep 60; done; echo "лимит сброшен"
   ```

   Waiting costs nothing. If the user writes during the wait, answer them; the wait keeps running.
6. **When the wait ends**: `ap.py answered`, a fresh reading. A point review that died with the limit — its agent came back with an error, or a ticket still in `review` has no reviewer running — is relaunched first: `ap.py ticket NN review`, the reviewer in the background. Then the launch the pause held back, by §3. Still over → arm the wait again for the new `resetsAt`.
7. **The app was closed**, or the limit was hit anyway → the session stopped. After the reset, `/sdev` resumes from the files (`phases/0-resume.md`, where Plus relaunches cut-off point reviews), and the guard starts again from the resume.

## 5. What it does not do

It never shortens the run to fit a limit — no skipped review, no merged tickets, no cheaper model than the plan chose. It only chooses **when** the next launch goes out. A run that does not fit one 5-hour window takes two; that is a statement in the report's timing, not a defect.
