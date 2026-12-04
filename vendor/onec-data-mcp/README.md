# onec-data-mcp runtime dependencies

`runtime-node-modules.tar.gz` содержит production-зависимости MCP-сервера из
`src/mcp/onec-data-mcp/package-lock.json`. Архив подготовлен без сетевой
установки из ранее проверенного локального комплекта той же разработки.

В архив не входят dev-зависимости TypeScript и `@types/node`. Нативных Node
модулей нет; runtime-зависимости состоят из переносимого JavaScript.

Распаковка выполняется `python tools/prepare_onec_data_mcp.py`. Содержимое
попадает в игнорируемый каталог `src/mcp/onec-data-mcp/node_modules`.
