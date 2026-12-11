# AI Tool 1C

Автономный проект для разработки и тесирования 1С с AI-агентом. Основной
интерфейс — Kilo Code, модель подключается через OpenAI-compatible LiteLLM.

## Карта проекта

| Зона | Что в ней хранится |
| --- | --- |
| [`platform/`](platform/README.md) | Общие CLI, Vanessa, read-only MCP и служебные тесты |
| [`solutions/`](solutions/README.md) | Конкретные задачи: исходники, feature, тесты и приёмка |
| `vendor/` | Неизменяемые снимки сторонних skills, Vanessa и runtime-зависимостей |
| `offline/` | Автономный Windows x64 комплект |
| [`runtime/`](runtime/README.md) | Локальные выгрузки, бэкапы, кэши и текущие отчёты; не хранятся в Git |
| `docs/` | Архитектура, безопасность, roadmap и схемы автоматизации |

`инструмент` отвечает на вопрос «как выполнять работу»; `solution` — «какая задача
была решена и чем это доказано».

## Быстрый старт

Требуется установленная платформа 1С; сама платформа и лицензия в проект не включены.

```bash
cp .v8-project.json.example .v8-project.json
python platform/cli/ai1c.py doctor
python platform/cli/ai1c.py verify-vendor
python platform/cli/ai1c.py offline-audit
python platform/cli/prepare_onec_data_mcp.py
```

После настройки `.v8-project.json`:

```bash
python platform/cli/ai1c.py inspect
python platform/cli/ai1c.py vanessa-prepare
python platform/vanessa/vanessa_interactive.py start --apply
python platform/vanessa/mcp_smoke.py
python platform/vanessa/mcp_call.py --list
```

Команды, меняющие базу (`backup`, `deploy`, `rollback`), по умолчанию выполняют только
dry-run. Для реального запуска нужен `--apply` и отдельное подтверждение пользователя.

## Документация

- [Архитектура](docs/ARCHITECTURE.md)
- [Безопасность](docs/SECURITY.md)
- [Roadmap](docs/ROADMAP.md)
- [Контуры управления 1С](docs/ONEC_AUTOMATION_MAP.md)
- [Схема Vanessa](docs/VANESSA_WORKFLOW.md)
- [Актуальное состояние](HANDOFF.md)
