# token-economy

Два скилла для Claude Code (терминал и VS Code), Cloudroom и Cursor, чтобы тратить меньше токенов без потери качества. Тексты скиллов на английском, агент отвечает на твоём языке.

| Скилл | Что делает |
|---|---|
| [token-economy](token-economy/SKILL.md) | короткие чаты и передача дел в новый, большое чтение вне основного чата, отключение лишнего, замер расхода |
| [model-economy](model-economy/SKILL.md) | самая дешёвая модель и усилие, которых хватает для задачи, для агентов и основного чата |

## Установка

Скопируй папки `token-economy` и `model-economy` в `~/.claude/skills/` (Windows: `C:\Users\<имя>\.claude\skills\`, для Cursor: `~/.cursor/skills/`) и открой новую сессию.

## Использование

Скажи «почему этот чат такой дорогой», «настрой экономию токенов» или «покажи, куда ушли токены». Перед отключением скиллов, коннекторов и плагинов агент спросит, что из них тебе не нужно.

## Сколько потрачено

Нужен Python 3.9+. Скрипт читает чаты Claude Code на этом компьютере и никуда ничего не отправляет.

```
python3 ~/.claude/skills/token-economy/scripts/usage_report.py --days 7
```

Windows (PowerShell):

```
py -X utf8 "$HOME\.claude\skills\token-economy\scripts\usage_report.py" --days 7
```

Покажет расход по моделям, по размеру контекста и самые дорогие чаты. Суммы считаются по ценам API на декабрь 2026 года: это оценка, а не счёт по подписке.

## Что где лежит

- `token-economy/reference/claude-code.md`: настройки и команды для терминала и VS Code
- `token-economy/reference/cloudroom.md`: то, что отличается в Cloudroom
- `token-economy/assets/settings.example.json`: пример настроек, из которого выбирают нужное, а не копируют целиком

## Лицензия

MIT, см. `LICENSE`.
