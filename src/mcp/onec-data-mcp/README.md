# onec-data-mcp

Локальный MCP-сервер проекта для read-only работы с прикладными данными 1С через
HTTP-сервис расширения `AIСервисДанных`.

Первый этап публикует семь инструментов:

- `find_types`, `describe_type`;
- `find_objects`, `read_object`;
- `describe_register`, `read_register_slice`, `read_register_history`.

`create_object` и `write_register_record` намеренно отсутствуют одновременно в
MCP и в HTTP-маршрутах расширения. Их нельзя включать только настройкой клиента.

## Настройки запуска

| Переменная | Назначение |
| --- | --- |
| `ONEC_DATA_URL` | URL до `/hs/objects` включительно |
| `ONEC_DATA_USER` | пользователь 1С |
| `ONEC_DATA_PASSWORD` | пароль; пустое значение допустимо |

Фактические значения хранятся только в игнорируемом `.kilo/onec-data.env`.
Образец находится в `.env.example` рядом с этим README.

Ожидаемый URL тестовой публикации:

```text
http://127.0.0.1/retailDemo_opt/hs/objects
```

## Проверка

Зависимости берутся из закреплённого офлайн-комплекта проекта. Сетевой
`npm install` для обычной работы не используется.

```bash
node --experimental-strip-types --test src/*.test.ts
./node_modules/.bin/tsc --noEmit
```

Подключение `onec-data` подготовлено в `.kilo/kilo.jsonc`, но остаётся
выключенным до загрузки расширения и обновления Apache-публикации.
