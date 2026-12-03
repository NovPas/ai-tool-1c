# Архитектура

```text
Kilo Code
  -> Qwen / внутренний LiteLLM
  -> AGENTS.md + project skills + vendored cc-1c-skills
  -> tools/ai1c.py
       -> CLI платформы 1С
       -> Vanessa runner
       -> проверки manifest/offline
  -> файловая тестовая база 1С
```

## Компоненты

- `vendor/cc-1c-skills-py` — неизменяемый снимок upstream Agent Skills.
- `vendor/vanessa` — закреплённый runtime, исходники, лицензии и manifest.
- `.kilo/skills` — инструкции, специфичные для проекта.
- `tools/ai1c.py` — единая безопасная точка входа.
- `.v8-project.json` — локальные подключения без попадания в Git.
- `examples/` — воспроизводимые эталонные задачи.
- `evaluation/` — критерии оценки модели.

Работа с прикладными данными через `onec-objects` MCP будет добавлена отдельным
этапом после базового сценария разработки расширения.
