# skills

Мои скиллы для Claude Code.

## sdev — Autopilot Plus

`/sdev` собирает приложение, сайт, бота или фичу под ключ из описания словами:
требования, спецификация, таски, субагенты, ревью, независимая приёмка и живой
дашборд. Это [Autopilot](https://github.com/nick-vels/skills) Никиты Велса
с двумя добавлениями:

- в конце сборки появляется **`docs/about.html`** — одностраничное пояснение
  к готовому проекту (что это, как пользоваться, что работает, как устроено,
  почему так, как запустить);
- **пауза перед лимитом**: перед каждым запуском субагентов сборка смотрит
  лимиты плана и, если следующий шаг не уложится, ждёт сброса на чистой
  границе и сама продолжает (в приложении Claude).

Куда ушли токены сборки — `python ~/.claude/skills/sdev/plus/measure-run.py "<папка проекта>"`.

Образец страницы — [`skills/sdev/plus/about-example.html`](skills/sdev/plus/about-example.html),
подробности — [`skills/sdev/plus/README.md`](skills/sdev/plus/README.md).

### Установка

Репозиторий приватный, поэтому на новом компьютере сначала один раз войди
в GitHub через git — откроется окно входа:

```bash
git ls-remote https://github.com/gsergdev-des/skills
```

Потом сам скилл:

```bash
npx skills add gsergdev-des/skills --skill sdev -g -y -a claude-code
```

И перезапусти Claude Code. Нужны Node.js (для `npx`) и Python (для дашборда сборки).

### Запуск

```text
/sdev что нужно построить
/sdev full deep интернет-магазин керамики
/sdev                ← продолжить прерванную сборку
```

### Обновление, когда вышла новая версия Autopilot

Всё вне `skills/sdev/plus/` собирается скриптом из оригинала — руками это не правится.

1. Поставить или обновить оригинал: `npx skills add nick-vels/skills --skill autopilot -g -y -a claude-code`
2. Пересобрать в клоне этого репозитория: `python skills/sdev/plus/sync.py`
3. Закоммитить и запушить.
4. На каждом компьютере: `npx skills update sdev -g`

## Лицензия

MIT — см. [LICENSE](LICENSE). Autopilot © Nick Vels, дополнения sdev © gsergdev-des.
