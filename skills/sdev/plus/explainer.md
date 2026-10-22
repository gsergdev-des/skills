# Plus — the one-page explainer

Autopilot Plus adds one artifact to the landing: **`docs/about.html`** — a single self-contained page that tells a person what this project is, how to use it, how it is built and why, on one page. The report is read once in the chat and scrolls away; the memory file is written for agents; `docs/architecture.md` exists only at T2+ and is written for developers. This page is for a human, in plain words, and it stays in the repository.

Read this file in Phase 8, **when the blind checker, the memory agent and (at T2+) the ADR agent have all returned** — before landing step 1 is closed and before `ap.py finish`. It runs in every mode and at every depth; nothing in it is a question to the user.

## 1. Whose file it is

- `docs/about.html` absent → **written** from the template (§2). In an existing project the page describes **the whole project as it stands now**, not only this run's feature.
- Present with `<!-- autopilot-plus:about -->` near its top → ours, and **updated, not rewritten** (§2a): a fresh page costs a read of the whole project; an update reads the page and what this run changed. A list of edits to a project that already has its page is the common case, and it is a T0 run.
- Present without the marker → the user's own page, never touched. The page is written to `.autopilot/<dir>/about.html` instead (§2), and the report names that path.

On a resume inside Phase 8: a page with the marker that passes §3 and already carries this run's date is kept; otherwise §2 or §2a runs again.

## 2. The explainer agent

**One fresh subagent, on the cheaper model** — `model: "sonnet"` in Claude Code, like the memory and ADR agents: the page retells what the blind checker and the ADRs already established, and the run's budget belongs to the code. Spawned once; a failed check in §3 goes back to the same agent by message, never to a new one. Its launch is a checkpoint of the limit guard (`plus/limits.md`).

| Receives | Never receives |
|---|---|
| every `*-brief.md` of the run, by path, oldest first — what was asked, in the user's words | `spec.md`, `tickets/` — they are the plan; the page describes the result |
| the blind checker's verdict, pasted whole, and the commands it ran with their output, verbatim | the chat |
| `manifest.md` by path — for the `dropped`, `deferred`, `placeholder`, `ASSUMPTION` and `D##` rows | `.env` |
| the repository; the memory file; `docs/architecture.md`, `docs/adr/`, `CONTEXT.md` when they exist | |
| `<skillDir>/plus/about-template.html` and `<skillDir>/plus/about-example.html`, by path | |
| the target path, the tier, the date | |

Its brief:

> Сделай одностраничное пояснение к готовому проекту — `<путь>`. Читатель —
> человек, не разработчик: заказчик проекта или тот, кому он его покажет.
> За пять минут он должен понять, что это, как этим пользоваться, что уже
> работает, как оно устроено и почему так.
>
> Скопируй шаблон `<skillDir>/plus/about-template.html` в `<путь>` и заполни его
> по комментариям `FILL` внутри; все `FILL`-комментарии удали. Раздел, которому
> нечего сказать, удали целиком — кроме «Что нужно от тебя» и «Что не вошло»:
> они остаются всегда, пустые — одной строкой («ничего не нужно», «вошло всё»).
> Стили и разметку шаблона не меняй — только текст и количество пунктов.
> Тон и объём — как в образце `<skillDir>/plus/about-example.html`; содержание
> бери только из источников ниже, из образца — ничего.
>
> Источники — только эти:
> - что просили — файлы брифа; `## Дополнения` — часть задачи, при расхождении
>   верно более позднее;
> - что работает — вердикт слепой приёмки ниже. «Работает» пишется только про
>   то, что там «реализовано»; «частично» и «нет» — прямо, без смягчений;
> - как устроено — код репозитория, файл памяти, `docs/architecture.md`,
>   `CONTEXT.md`. Описывай то, что есть в коде, а не намерения;
> - почему так — `docs/adr/`, строки `ASSUMPTION` и `D##` в `manifest.md`;
> - что не вошло и что нужно от человека — строки `dropped`, `deferred`,
>   `placeholder` в `manifest.md` и `.env.example`.
>
> Не открывай `spec.md`, `tickets/` и `.env`. Не вызывай скиллы и слэш-команды,
> не запускай своих агентов, ничего не устанавливай и не запускай проект —
> запуск уже проверен, команды ниже.
>
> Пиши по-русски, простыми словами, на «ты». Термин, без которого не обойтись,
> объясни в скобках при первом упоминании. Никаких диффов, имён тестов
> и внутренних номеров (R03, A01, D02) — читателю они ничего не говорят.
> Имена файлов и команды — только в разделах «Как запустить» и «Где что лежит».
>
> **Одна страница**: около 400–700 слов на всё, по размеру проекта — у лендинга
> меньше, у системы с базой и ролями больше. «Как устроено» — 3–6 частей на схеме,
> не дерево папок. «Почему так» — 3–5 решений, которые человек мог бы оспорить,
> по строке на каждое.
>
> Секреты — только именами переменных. Никаких выдуманных фактов о заказчике:
> где в проекте заглушка — так и пиши. Страница самодостаточна: никаких внешних
> скриптов, шрифтов, картинок и стилей.
>
> Пиши только в `<путь>`; больше ничего в репозитории не меняй. Верни путь
> и три строки: что вошло, что пропущено и почему.
>
> Дата сборки: <ГГГГ-ММ-ДД>. Размер проекта: <T0–T3>.
>
> Вердикт слепой приёмки:
> <целиком>
>
> Команды, которыми поднимали проект, и их результат:
> <дословно>

## 2a. Updating an existing page

The same agent and model as §2; what it receives is narrower. The previous landing is `L=$(git log -1 --format=%H --grep='^Autopilot: сборка сдана$')` — this run's own final commit is not made yet. No such commit → §2, a full write.

| Receives | Never receives |
|---|---|
| the page itself, by path | the whole repository — only the files the change list names, when a section needs them |
| this run's `*-brief.md` files, by path | `spec.md`, `tickets/`, `.env`, the chat |
| the blind checker's verdict, pasted whole, and its commands with their output | |
| the change list, pasted: `git log --format='%s' $L..HEAD` and `git diff --stat $L..HEAD -- . ':!.autopilot'` | |
| `manifest.md` by path — the same rows as in §2 | |

Its brief:

> Обнови страницу-пояснение `<путь>` после новой сборки. Это правка, а не новая
> страница: меняй только то, чего коснулась сборка, остальное оставь слово в слово.
>
> Что изменилось — файлы брифа этой сборки, вердикт слепой приёмки и список
> изменений ниже. Файлы из списка открывай, только если без них раздел не
> поправить. Что теперь работает и что нет — только по вердикту.
> В шапке (`.meta`): дата этой сборки и одна фраза «в этой сборке: …» —
> отдельным `<span>`, если его ещё нет. Разделы, которые
> сборка не изменила, не трогай, даже если хочется переформулировать.
> Сборка ничего не изменила для читателя (внутренняя правка) — только дата
> и фраза в шапке.
>
> Правила прежние: по-русски, простыми словами, на «ты»; без внутренних номеров
> (R03, A01); секреты — только именами; ничего внешнего на странице;
> не открывай `spec.md`, `tickets/` и `.env`; не вызывай скиллы и не запускай
> своих агентов; пиши только в `<путь>`. Верни путь и одну строку: какие
> разделы изменены.
>
> Дата сборки: <ГГГГ-ММ-ДД>.
>
> Вердикт слепой приёмки:
> <целиком>
>
> Команды, которыми поднимали проект, и их результат:
> <дословно>
>
> Список изменений:
> <дословно>

## 3. Check it before it lands

Not a review of the prose — five checks, **all in one Bash call**: the four counts below, plus `sed -n '/id="status"/,/<\/section>/p' <путь>` for the fifth. A failure goes back to the same agent in one message naming every failed check.

1. **Ours and finished** — `grep -c "autopilot-plus:about" <путь>` → 1, `grep -c "FILL" <путь>` → 0.
2. **Nothing from outside** — `grep -ciE '(src|href)="(https?:)?//|@import|url\((https?:)?//' <путь>` → 0. A plain link the reader may click, such as the local address of the running project, is written as text, not as `href`.
3. **No secret values** — when `.env` exists, without printing anything from it: `grep -cF -f <(sed -n 's/^[A-Za-z_][A-Za-z0-9_]*=//p' .env | tr -d "\"'" | grep -E '.{6,}') <путь>` → 0.
4. **No internal ids** — `grep -cE '\b[RADG][0-9]{2}\b' <путь>` → 0.
5. **«Что уже работает» matches the verdict** — read that section once yourself: every item marked as working is «реализовано» in the blind checker's verdict; every 🔴 mismatch of the verdict appears there as «частично» or «не работает».

## 4. Into the landing

- **Landing step 1** includes this page; the **final commit** carries `docs/about.html` — it is already in both path lists of `phases/8-final.md` in Plus. A page written into `.autopilot/<dir>/` goes in with `.autopilot`.
- **The report**, «Где что лежит»: the line about the page is already in the Plus template; give the real path if it went to `.autopilot/<dir>/`.
- **After the report, open the page once.** In the pane beside the chat, with the absolute `file:///…` address — the page fetches nothing, so the `data:` loading that breaks the dashboard does it no harm; otherwise `start`, `open` or `xdg-open` on the file. `$SSH_CONNECTION` or `$CI` set → open nothing. A failure to open is not an error: the path is already in the report.
