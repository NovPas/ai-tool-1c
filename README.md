# AI Tool 1C

Автономный эталонный проект для разработки и тестирования 1С с AI-агентом.
Основной интерфейс — Kilo Code, модель подключается через OpenAI-compatible
LiteLLM. Все инструменты разработки, Agent Skills и Vanessa хранятся внутри
проекта и проверяются без доступа к интернету.

## Быстрый старт

Требуется установленная платформа 1С. Сама платформа и лицензия 1С в проект не
включены.

```bash
cp .v8-project.json.example .v8-project.json
python tools/ai1c.py doctor
python tools/ai1c.py verify-vendor
python tools/ai1c.py offline-audit
python tools/prepare_onec_data_mcp.py
```

После настройки путей в `.v8-project.json`:

```bash
python tools/ai1c.py inspect
python tools/ai1c.py vanessa-prepare
python tools/vanessa_interactive.py start --apply
python tools/mcp_smoke.py
python tools/mcp_call.py --list
```

Команды, меняющие базу (`backup`, `deploy`, `rollback`), по умолчанию ничего не
делают. Для реального запуска требуется `--apply`; Kilo дополнительно должен
запрашивать подтверждение пользователя.

## Что уже находится в проекте

- полная Python-сборка `cc-1c-skills`;
- Vanessa Automation `1.2.043.45`;
- `client_mcp` `0.6.6`;
- `VAExtension` `1.32`;
- read-only `onec-data-mcp` и исходники расширения `AIСервисДанных`;
- закреплённые production-зависимости `onec-data-mcp` без сетевой установки;
- исходные архивы и лицензии Vanessa/client_mcp;
- проектные skills и настройки Kilo;
- скрипты проверки целостности и офлайн-аудита.
- Windows x64 offline kit: Python 3.13, Node.js 24 LTS, Kilo Code VSIX,
  BSL Language Server с собственным Java runtime, Python wheels и Chromium для
  Playwright/web-test.

## Документация

- [ARCHITECTURE.md](ARCHITECTURE.md) — устройство решения;
- [SECURITY.md](SECURITY.md) — подтверждения и секреты;
- [ROADMAP.md](ROADMAP.md) — дальнейшие этапы;
- [HANDOFF.md](HANDOFF.md) — актуальное состояние.
- [ONEC_AUTOMATION_MAP.md](ONEC_AUTOMATION_MAP.md) — контуры постановки задач,
  разработки, управления формами, данных и тестирования вокруг 1С.
- [VANESSA_WORKFLOW.md](VANESSA_WORKFLOW.md) — взаимодействие Vanessa,
  управляющей и тестируемой баз.
- [offline/README.md](offline/README.md) — установка без интернета на Windows.
- [features/ai-control-nomenclature.feature](features/ai-control-nomenclature.feature)
  — MVP-сценарий Vanessa.
