# Схема работы Vanessa Automation

Схема отражает текущую архитектуру стенда `AI Tool 1C`: интерактивное
управление через MCP и финальный пакетный прогон Vanessa.

```mermaid
flowchart LR
    Agent["Codex / AI-агент"]
    Runner["Пакетный runner<br/>platform/vanessa/vanessa_run.py"]
    Feature["Gherkin-сценарий<br/>*.feature"]

    subgraph Files["Локальный комплект проекта"]
        EPF["vanessa-automation-single.epf<br/>Vanessa Automation 1.2.043.45"]
        MCP_CFE["client_mcp.cfe<br/>MCP-сервер 0.6.6"]
        VA_CFE["VAExtension.1.32.cfe<br/>вспомогательные тестовые функции"]
        Config["VAParams-mcp.json<br/>профиль AI Tool 1C"]
    end

    subgraph Manager["Отдельная управляющая база 1С<br/>/opt/1c-data/VA_AI_TOOL_1C"]
        ClientMCP["Расширение client_mcp<br/>48 MCP-инструментов"]
        Vanessa["Vanessa Automation<br/>запущена как внешняя обработка"]
        TestManager["Режим 1С<br/>/TESTMANAGER"]
    end

    subgraph Target["Основная тестируемая база<br/>/opt/1c-data/retailDemo"]
        TestClient["Тонкий клиент 1С<br/>/TESTCLIENT"]
        VAExtension["Расширение VAExtension<br/>дополнительные тестовые операции"]
        OurExtension["Наша доработка<br/>AIКонтрольНоменклатуры"]
        UI["Формы и данные<br/>Розницы 3.0"]
    end

    subgraph Results["Результаты пакетной проверки"]
        Status["status.txt = 0"]
        JUnit["JUnit<br/>failures = 0, errors = 0"]
        Logs["steps.log и manager.log"]
    end

    MCP_CFE -.->|установлено| ClientMCP
    EPF -->|открывается через /Execute| Vanessa
    VA_CFE -.->|установлено| VAExtension
    Config --> Vanessa

    Agent -->|HTTP MCP / JSON-RPC<br/>127.0.0.1:48200| ClientMCP
    ClientMCP -->|интерактивные команды| TestManager
    Vanessa --> TestManager

    Feature --> Runner
    Runner -->|запускает пакетный прогон| Vanessa

    TestManager -->|стандартный механизм 1С<br/>порт 48210 или 48250| TestClient
    TestClient --> UI
    UI --> OurExtension

    TestClient -.->|шаги с пометкой «Расширение»| VAExtension
    VAExtension -.->|BSL-код, данные формы,<br/>состояние объектов| UI

    Vanessa -->|формирует отчёты| Status
    Vanessa --> JUnit
    Vanessa --> Logs

    classDef manager fill:#e8f1ff,stroke:#4776b4,color:#111;
    classDef target fill:#eaf8ed,stroke:#4c8b57,color:#111;
    classDef files fill:#f3edff,stroke:#7559a6,color:#111;
    classDef results fill:#fff4df,stroke:#a8792c,color:#111;

    class ClientMCP,Vanessa,TestManager manager;
    class TestClient,VAExtension,OurExtension,UI target;
    class EPF,MCP_CFE,VA_CFE,Config files;
    class Status,JUnit,Logs results;
```

`VAExtension` расширяет возможности тестирования на стороне клиента, но в
текущем MVP-сценарии проверки номенклатуры непосредственно не используется.
