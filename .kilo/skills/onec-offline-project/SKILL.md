---
name: onec-offline-project
description: Проверяет и упаковывает этот автономный проект 1С, когда нужно убедиться, что skills, Vanessa, runtime и зависимости работают без интернета.
---

# Автономный проект 1С

1. Запусти `python platform/cli/ai1c.py doctor` и `verify-vendor`.
2. Запусти `python platform/cli/ai1c.py offline-audit`; не игнорируй ошибки project-owned
   scripts/config.
3. Не используй глобальные plugin caches или файлы курса.
4. Если компонента нет, зафиксируй её в `HANDOFF.md` и остановись. Не скачивай её
   во время обычной задачи.
5. После изменения vendor обнови manifest и повтори проверку из чистого каталога.
