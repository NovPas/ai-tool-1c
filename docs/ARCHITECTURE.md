# Архитектура

```text
Kilo Code
  -> Qwen / внутренний LiteLLM
  -> AGENTS.md + project skills + vendored cc-1c-skills
  -> platform/cli/ai1c.py
       -> CLI платформы 1С
       -> Vanessa runner
       -> проверки manifest/offline
  -> файловая тестовая база 1С
```

## Компоненты

- `vendor/cc-1c-skills-py` — неизменяемый снимок upstream Agent Skills.
- `vendor/vanessa` — закреплённый runtime, исходники, лицензии и manifest.
- `.kilo/skills` — инструкции, специфичные для проекта.
- `platform/cli/ai1c.py` — единая безопасная точка входа.
- `.v8-project.json` — локальные подключения без попадания в Git.
- `solutions/` — воспроизводимые прикладные решения с приёмкой.
- `evaluation/` — критерии оценки модели.

Работа с прикладными данными подготовлена через read-only MCP-сервер
`onec-data-mcp` (`onec-data` в Kilo) и расширение `AIСервисДанных`:

```text
Kilo Code
  -> onec-data (stdio MCP)
  -> onec-data-mcp
  -> HTTP Basic / Apache
  -> /retailDemo_opt/hs/objects
  -> AIСервисДанных
  -> метаданные и прикладные данные 1С (только чтение)
```

До отдельного этапа записи отсутствуют `create_object`,
`write_register_record` и соответствующие POST-маршруты.
