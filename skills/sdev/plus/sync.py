#!/usr/bin/env python3
"""Пересобирает sdev (Autopilot Plus) из установленного оригинала Autopilot.

    python ~/.claude/skills/sdev/plus/sync.py [путь к оригиналу]

Берёт оригинал (по умолчанию ~/.claude/skills/autopilot), копирует его целиком
и вносит правки Plus по якорям в тексте. Всё собирается во временной папке:
если обязательный якорь не нашёлся, установленный Plus не трогается.
Папка plus/ (этот скрипт, шаблон страницы, этап explainer.md) не пересобирается.
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

PLUS = Path(__file__).resolve().parent
FORK = PLUS.parent
UPSTREAM = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / ".claude" / "skills" / "autopilot"
NAME = "sdev"

applied, skipped = [], []


class Miss(Exception):
    pass


def patch(path, title, fn, required=True):
    text = path.read_text(encoding="utf-8")
    try:
        new = fn(text)
    except Miss as e:
        if required:
            sys.exit("! %s: %s — %s\n  Plus не тронут; правку нужно перенести вручную." % (path.name, title, e))
        skipped.append("%s: %s (%s)" % (path.name, title, e))
        return
    path.write_text(new, encoding="utf-8", newline="\n")
    applied.append("%s: %s" % (path.name, title))


def once(old, new):
    def fn(text):
        n = text.count(old)
        if n != 1:
            raise Miss("якорь найден %d раз, нужен 1: %r" % (n, old[:70]))
        return text.replace(old, new)
    return fn


def all_of(old, new):
    def fn(text):
        if old not in text:
            raise Miss("якорь не найден: %r" % old[:70])
        return text.replace(old, new)
    return fn


def regex_once(pattern, repl, flags=re.M):
    def fn(text):
        new, n = re.subn(pattern, repl, text, flags=flags)
        if n != 1:
            raise Miss("шаблон совпал %d раз, нужен 1: %s" % (n, pattern[:70]))
        return new
    return fn


def build(dst):
    skill = dst / "SKILL.md"
    final = dst / "phases" / "8-final.md"
    instruments = dst / "phases" / "0-instruments.md"

    # SKILL.md — имя, описание, пометка Plus, строка этапа 8
    patch(skill, "имя навыка", regex_once(r"^name: autopilot$", "name: " + NAME))
    patch(skill, "описание", regex_once(
        r"^(description: .*?)\s*$",
        r"\1 Ends with a one-page explainer of the finished project (docs/about.html)."))
    patch(skill, "заголовок и пометка Plus", once(
        "# Autopilot\n",
        "# Autopilot Plus\n\n"
        "> **Plus.** This is Autopilot unchanged, with two additions. **The explainer:** Phase 8 ends with a one-page "
        "explainer of the finished project, `docs/about.html`, written by a subagent and checked before landing — "
        "`plus/explainer.md`, read where `phases/8-final.md` points to it. **The limit guard:** before every message "
        "that launches subagents, the plan limits are read and the launch either goes out or waits for the reset — "
        "`plus/limits.md`, read at preflight and kept for the whole run. Rebuilt from the original by `plus/sync.py`.\n"))
    patch(skill, "таблица этапов: 8 Final", once(
        "| 8 Final | `phases/8-final.md`, and `phases/9-memory.md` before spawning | blind acceptance, memory, progress file, report |",
        "| 8 Final | `phases/8-final.md`, and `phases/9-memory.md` before spawning, then `plus/explainer.md` | blind acceptance, memory, progress file, the one-page explainer, report |"),
        required=False)
    patch(skill, "список файлов: docs/about.html", regex_once(
        r"^(CONTEXT\.md {2,}.*)$",
        r"\1\ndocs/about.html                        the one-page explainer for a human (Plus)"),
        required=False)

    # 8-final.md — новый шаг, строка в отчёте, порядок приземления, коммит
    patch(final, "шаг 2½: страница-пояснение", once(
        "\n## 3. The final report",
        "\n## 2½. The one-page explainer (Plus)\n\n"
        "When the blind checker, the memory agent and (at T2+) the ADR agent have all returned, **read `plus/explainer.md` "
        "(in `skillDir`) and do what it says** — before the report, before `ap.py finish`.\n"
        "\n## 3. The final report"))
    patch(final, "коммит: docs/about.html", all_of(
        "docs/adr CONTEXT.md", "docs/adr docs/about.html CONTEXT.md"))
    patch(final, "отчёт: строка в «Где что лежит»", once(
        "- Описание проекта для следующего раза — `AGENTS.md` в корне\n",
        "- Что это за проект, как устроен и почему так — на одной странице: `docs/about.html`\n"
        "- Описание проекта для следующего раза — `AGENTS.md` в корне\n"),
        required=False)
    patch(final, "приземление: шаг 1", once(
        "1. The memory file (or its proposal), the ADRs, the glossary and the progress file are written.",
        "1. The memory file (or its proposal), the ADRs, the glossary and the progress file are written, "
        "and the one-page explainer has passed its checks (`plus/explainer.md`)."),
        required=False)

    # Защита лимитов: указатель под заголовком каждого этапа, который запускает субагентов
    pointer = {
        "0-preflight.md": "Load `get_usage` and take the first reading here, for the opening block — `plus/limits.md` "
                          "(in `skillDir`), read now and kept for the whole run.",
        "0-resume.md": "A resume skips preflight, so load `get_usage` and read `plus/limits.md` (in `skillDir`) here, "
                       "kept for the rest of the run. And a ticket left in `review` with its commit in `HEAD` lost its "
                       "point reviewer — most likely to a limit: relaunch that review (`ap.py ticket NN review`, the "
                       "reviewer in the background) beside the first launch.",
        "5-subagents.md": "Every launch below — a wave, and a point review in the background — is a checkpoint: "
                          "the reading rides in the launch message itself (`plus/limits.md`).",
        "5-repair.md": "A repair, a retry or a fresh restart is a launch — a checkpoint (`plus/limits.md`).",
        "6-review.md": "Every review launch — a point review in the background too — is a checkpoint (`plus/limits.md`).",
        "8-final.md": "The blind checker and the Phase 8 agents are launches — checkpoints (`plus/limits.md`).",
    }
    for name, text in pointer.items():
        patch(dst / "phases" / name, "лимиты: указатель", regex_once(
            r"\A(# [^\n]+\n)", r"\1\n> **Plus — limits.** " + text.replace("\\", "\\\\") + "\n", flags=0))

    # 0-instruments.md — skillDir должен указывать на Plus, а не на оригинал рядом
    patch(instruments, "поиск skillDir", once(
        "-name dashboard-template.html",
        "-path '*/%s/phases/dashboard-template.html'" % NAME))
    patch(instruments, "строка про новую версию", once(
        "one line, not a question, never an update mid-run.",
        "one line, not a question, never an update mid-run. In Plus, append to that line: "
        "«чтобы /%s её получил, пересобери его — `<skillDir>/plus/README.md`, раздел «Обновление»»." % NAME),
        required=False)

    # Слэш-команда во всех текстах: /autopilot → /<NAME> (пути вида .autopilot/ не трогаются)
    slash = re.compile(r"(?<![\w./-])/autopilot(?![\w-])")
    n = 0
    for md in dst.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new, k = slash.subn("/" + NAME, text)
        if k:
            md.write_text(new, encoding="utf-8", newline="\n")
            n += k
    applied.append("слэш-команда /%s: %d замен" % (NAME, n))

    # Шапка SKILL.md должна читаться как YAML: в значении без кавычек нельзя «: » и « #»
    head = skill.read_text(encoding="utf-8").split("---")[1]
    for line in head.splitlines():
        m = re.match(r"^([\w-]+):[ \t]+(.+)$", line)
        if m and m.group(2)[0] not in "\"'|>" and re.search(r": | #", m.group(2)):
            sys.exit("! SKILL.md: поле %s сломает YAML («: » или « #» без кавычек) — Plus не тронут" % m.group(1))

    # Claude Code раскрывает @-упоминания в тексте скилла и прикладывает файл при каждом запуске
    mentions = re.findall(r"(?<![\w`])@[\w./-]+\.\w+", skill.read_text(encoding="utf-8"))
    if mentions:
        skipped.append("SKILL.md: @-упоминания %s — Claude Code приложит эти файлы к каждому запуску" % ", ".join(sorted(set(mentions))))


def main():
    if not (UPSTREAM / "SKILL.md").is_file():
        sys.exit("! Оригинал не найден: %s\n  Установи его: npx skills add nick-vels/skills --skill autopilot -g -y -a claude-code" % UPSTREAM)
    if UPSTREAM.resolve() == FORK.resolve():
        sys.exit("! Оригинал и Plus — одна папка: %s" % FORK)
    head = (UPSTREAM / "SKILL.md").read_text(encoding="utf-8")
    if not re.search(r"^name: autopilot$", head, re.M):
        sys.exit("! %s — не оригинальный Autopilot (нет строки name: autopilot)" % UPSTREAM)
    version = (re.search(r"^\s*version:\s*[\"']?([\w.+-]+)", head, re.M) or [None, "?"])[1]

    tmp = Path(tempfile.mkdtemp(prefix=NAME + "-"))
    try:
        dst = tmp / NAME
        shutil.copytree(UPSTREAM, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", "plus"))
        build(dst)
        # Замена: всё, кроме plus/, удаляется и копируется заново
        FORK.mkdir(parents=True, exist_ok=True)
        for item in FORK.iterdir():
            if item.name == "plus":
                continue
            shutil.rmtree(item) if item.is_dir() and not item.is_symlink() else item.unlink()
        for item in dst.iterdir():
            target = FORK / item.name
            shutil.copytree(item, target) if item.is_dir() else shutil.copy2(item, target)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    try:
        source = "~/" + UPSTREAM.resolve().relative_to(Path.home().resolve()).as_posix()
    except ValueError:
        source = UPSTREAM.as_posix()
    (PLUS / "BUILD.txt").write_text(
        "Собрано из: %s\nВерсия оригинала: %s\n\nПрименено:\n%s\n\nПропущено:\n%s\n" % (
            source, version,
            "\n".join("  + " + a for a in applied),
            "\n".join("  - " + s for s in skipped) or "  —"),
        encoding="utf-8", newline="\n")
    print("Plus собран из Autopilot %s: %s" % (version, FORK))
    for a in applied:
        print("  + " + a)
    for s in skipped:
        print("  - пропущено: " + s)
    if skipped:
        print("Необязательные правки пропущены — Plus работает, но стоит перенести их вручную.")


if __name__ == "__main__":
    main()
