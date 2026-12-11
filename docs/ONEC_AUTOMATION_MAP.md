# Контуры управления 1С

Схема показывает, как проект получает постановку задачи, исследует целевую
информационную базу и выбирает подходящий контур работы.

`✅` — контур уже работает, `🟡` — реализован частично, `⬜` — запланирован.
Целевая база на схеме не привязана к `retailDemo`: те же контуры должны
подключаться к другим базам через локальный `.v8-project.json`.

```mermaid
flowchart TB
    User["Пользователь<br/>что прочитать, проверить<br/>или доработать"]

    subgraph Task["✅ Постановка задачи"]
        Discovery["onec-task-discovery<br/>проектный skill"]
        Research["Исследование только на чтение<br/>конфигурация, формы, данные, документация"]
        Questions["Уточнение требований<br/>по 1–3 существенных вопроса"]
        Brief["Согласованная карточка задачи<br/>границы, решение, приёмка, риски"]

        Discovery --> Research
        Research --> Questions
        Questions --> Brief
    end

    OneC["1С:Предприятие<br/>целевая информационная база"]
    ProjectDocs["Локальная документация и исходники<br/>AGENTS, HANDOFF, XML, BSL"]

    subgraph Development["✅ Разработка"]
        Agent["Codex / Kilo Code"]
        Skills["cc-1c-skills<br/>cf-info · meta-info · form-info<br/>cfe-* · meta-* · form-*"]
        Sources["Решения и BSL<br/>solutions/&lt;task&gt;"]
        Validation["Валидация<br/>cfe-validate · meta-validate<br/>form-validate"]

        Agent --> Skills
        Skills --> Sources
        Sources --> Validation
    end

    subgraph Forms["✅ Управление формами"]
        Vanessa["Vanessa Automation"]
        ClientMCP["client_mcp<br/>интерактивные команды"]
        VAExtension["VAExtension<br/>дополнительные тестовые операции"]

        Vanessa --> ClientMCP
        Vanessa -.-> VAExtension
    end

    subgraph Reading["Получение данных"]
        ReadUI["✅ Через интерфейс 1С<br/>и Vanessa"]
        ReadMCP["🟡 onec-data-mcp<br/>7 read-only MCP-инструментов"]
        DataService["🟡 AIСервисДанных<br/>7 GET-методов; внедрение в базы впереди"]

        ReadMCP --> DataService
    end

    subgraph Writing["Изменение данных"]
        WriteUI["✅ Через штатный интерфейс 1С<br/>и сценарии Vanessa"]
        WriteMCP["⬜ Прямое изменение через MCP<br/>после отдельного проектирования<br/>ограничений и подтверждений"]
    end

    subgraph Testing["✅ Проверка результата"]
        Feature["Gherkin *.feature"]
        Batch["Пакетный Vanessa-прогон"]
        Result["status.txt = 0<br/>JUnit без failures и errors"]

        Feature --> Batch --> Result
    end

    User --> Discovery
    ProjectDocs --> Research
    Research -.->|"проверка фактов"| OneC
    Brief --> Agent
    Brief --> Vanessa
    Brief --> ReadUI
    Brief --> ReadMCP
    Brief --> WriteUI
    Brief -.-> WriteMCP

    Skills <-->|"метаданные и исходники"| OneC
    ClientMCP <-->|"TestManager / TestClient"| OneC
    VAExtension -.-> OneC
    ReadUI --> OneC
    DataService -.->|"HTTP-сервис 1С"| OneC
    WriteUI --> OneC
    WriteMCP -.-> OneC
    OneC --> Batch

    classDef ready fill:#e8f6ec,stroke:#3f7f4c,color:#111;
    classDef partial fill:#fff4d6,stroke:#aa7b20,color:#111;
    classDef planned fill:#f1f1f1,stroke:#777,color:#333,stroke-dasharray: 5 5;
    classDef core fill:#e8f1ff,stroke:#3f6fa8,color:#111,stroke-width:2px;

    class Discovery,Research,Questions,Brief,Agent,Skills,Sources,Validation,Vanessa,ClientMCP,VAExtension,ReadUI,WriteUI,Feature,Batch,Result ready;
    class ReadMCP,DataService partial;
    class WriteMCP planned;
    class OneC core;
```

Главная точка расширения — `onec-data-mcp`. Сейчас его исходники и read-only
контракт подготовлены, но расширение `AIСервисДанных` ещё не внедрено в целевые
базы. Прямая запись через MCP специально оставлена отдельным будущим этапом:
сначала для неё нужно определить разрешённые операции, проверки и модель
подтверждения изменений.
