# Plus — the limit guard

On a subscription plan a run can hit the 5-hour or the weekly limit in the middle of a wave. The session then stops with whatever was in flight: half-written tickets are lost and paid for twice, and the dashboard keeps ticking. The guard stops **between** launches instead — at a clean boundary, everything landed — and, for the 5-hour limit, carries on by itself after the reset.

## 1. The numbers

`get_usage` of the Claude desktop app — `mcp__ccd_session_mgmt__get_usage`, no arguments. When it is listed as deferred, load it once with ToolSearch (`select:mcp__ccd_session_mgmt__get_usage`) at preflight. It returns `plan.windows` — «5-hour limit», «Weekly · all models» and any per-model weekly window — each with `percentUsed` and `resetsAt` (UTC), and `context.tokensUsed` of this session.

- **`plan.status` is `not_applicable`** (an API key, no plan limits) → the guard is off for the run. Nothing is said.
- **No such tool** (Claude Code in a terminal), or **`unavailable`** twice in a row → the guard is off. One line in the opening block: «Лимиты не видны — паузы перед лимитом не будет. Если сборка упрётся в лимит, после сброса напиши `/sdev`: она продолжится с того же места.»

## 2. When to check

**A checkpoint is every message that launches subagents**: a wave of executors, a point review, the branch review, a repair or a retry, the blind checker, the Phase 8 agents. And once at preflight, for the opening block.

The reading **rides in the message before the launch** — with the previous ticket's `done` and commit, or with `ap.py stage` — never in a message of its own: every message of yours re-reads your whole context. The launch then goes out in the next message, on the numbers just read. Everything launched has returned by then, so a checkpoint never has work in flight.

## 3. The decision

- `U5` — 5-hour `percentUsed`; `UW` — the highest weekly `percentUsed` that applies to the models this run uses.
- `E` — what one launch is expected to cost: **the largest rise of `U5` between two consecutive checkpoints in this run**. Until the first rise is measured, `E = 20`. A pair of readings with different `resetsAt` measures nothing — skip it. After a compaction `E` starts again from 20.

| Reading | Do |
|---|---|
| `U5 + E < 95` and `UW < 95` | launch |
| `U5 + E ≥ 95` | pause until the 5-hour reset — §4, with the automatic resume |
| `UW ≥ 95` | stop until the weekly reset — §4, no automatic resume |

Append the reading to the one plain line the user gets after each ticket: «Бот принимает заявки — 3 из 8 готово · лимит 5 ч: 62%». In the opening block: «Лимиты: 5 ч — 51% (сброс в 00:59), неделя — 38%». Local time: `date -d "<resetsAt>" +%H:%M`.

## 4. The pause

1. Land what has returned, as usual — `done`, commit.
2. `python3 .autopilot/ap.py ask stop --note "пауза до HH:MM — лимит 5 ч: NN%"` (weekly: «до <дата> — недельный лимит: NN%»). The dashboard says «Ждём», and its clocks stop.
3. One message to the user, nothing more:
   - 5-hour: «Пауза: лимит на 5 часов израсходован на NN%, следующий шаг в него не уложится. Сброс в HH:MM — продолжу сам, если приложение будет открыто. Если закроешь его — после сброса напиши `/sdev`.»
   - weekly: «Стоп: недельный лимит — NN%, сброс <дата, время>. Тогда напиши `/sdev` — сборка продолжится с этого места.»
4. **5-hour only — the automatic resume.** In the same message, Bash with `run_in_background: true`:

   ```bash
   T=$(( $(date -d "<resetsAt>" +%s) + 120 )); until [ "$(date +%s)" -ge "$T" ]; do sleep 60; done; echo "лимит сброшен"
   ```

   Waiting costs nothing. When the command exits you are invoked again: `ap.py answered`, a fresh reading (§3), and the launch the pause held back. Still over → arm the wait again for the new `resetsAt`. If the user writes during the wait, answer them; the wait keeps running.
5. **The app was closed**, or the limit was hit anyway mid-wave → the session stopped. After the reset, `/sdev` resumes from the files (`phases/0-resume.md`); the guard starts again from preflight.

## 5. What it does not do

It never shortens the run to fit a limit — no skipped review, no merged tickets, no cheaper model than the plan chose. It only chooses **when** the next launch goes out. A run that does not fit one 5-hour window takes two; that is a statement in the report's timing, not a defect.
