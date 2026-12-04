import assert from "node:assert/strict";
import { test } from "node:test";

import type { ServiceClient, ServiceRequest, ToolResult } from "./client.ts";
import {
  executeTool,
  limitArg,
  missingArg,
  objectArg,
  stringArg,
  unknownTool,
} from "./execute.ts";

const OK_TEXT = '{"items":[],"hasMore":false}';

function fakeClient(): { client: ServiceClient; requests: ServiceRequest[] } {
  const requests: ServiceRequest[] = [];
  const client: ServiceClient = {
    async request(input): Promise<ToolResult> {
      requests.push(input);
      return { text: OK_TEXT, isError: false };
    },
  };
  return { client, requests };
}

test("передаёт целый limit как есть и не подставляет отсутствующий", async () => {
  const { client, requests } = fakeClient();

  const result = await executeTool("find_types", { q: "счет", limit: 0 }, client);
  assert.deepEqual(result, { text: OK_TEXT, isError: false });
  await executeTool("find_types", { q: "счет", limit: -3 }, client);
  await executeTool("find_types", { q: "счет" }, client);
  await executeTool("find_types", { q: "счет", лишний: "x", extra: 1 }, client);

  assert.equal(requests.length, 4);
  assert.equal(requests[0]!.method, "GET");
  assert.equal(requests[0]!.path, "/types");
  assert.deepEqual(requests[0]!.query, [
    ["q", "счет"],
    ["limit", "0"],
  ]);
  assert.deepEqual(requests[1]!.query, [
    ["q", "счет"],
    ["limit", "-3"],
  ]);
  assert.deepEqual(requests[2]!.query, [["q", "счет"]]);
  assert.deepEqual(requests[3]!.query, [["q", "счет"]]);
});

test("пустая строка q уходит в запрос", async () => {
  const { client, requests } = fakeClient();

  await executeTool("find_types", { q: "" }, client);

  assert.deepEqual(requests.map((request) => request.query), [[["q", ""]]]);
});

test("поиск объектов, описание и чтение собирают свои запросы", async () => {
  const { client, requests } = fakeClient();

  await executeTool(
    "find_objects",
    { limit: 5, q: "100", type: "Документ.Счет" },
    client,
  );
  await executeTool("describe_type", { name: "Справочник.Контрагенты" }, client);
  await executeTool(
    "read_object",
    { id: "abc", type: "Справочник.Контрагенты" },
    client,
  );

  assert.deepEqual(requests, [
    {
      method: "GET",
      path: "/search",
      query: [
        ["type", "Документ.Счет"],
        ["q", "100"],
        ["limit", "5"],
      ],
    },
    {
      method: "GET",
      path: "/type",
      query: [["name", "Справочник.Контрагенты"]],
    },
    {
      method: "GET",
      path: "/object",
      query: [
        ["type", "Справочник.Контрагенты"],
        ["id", "abc"],
      ],
    },
  ]);
});

const invalidCalls: Array<[string, string, unknown, string]> = [
  ["нет args", "find_types", undefined, missingArg("q")],
  ["нет q", "find_types", {}, missingArg("q")],
  ["q число", "find_types", { q: 5 }, stringArg("q")],
  ["limit строка", "find_types", { q: "a", limit: "20" }, limitArg()],
  ["limit дробь", "find_types", { q: "a", limit: 1.5 }, limitArg()],
  ["limit бесконечность", "find_types", { q: "a", limit: Infinity }, limitArg()],
  [
    "limit у find_objects",
    "find_objects",
    { type: "Т", q: "a", limit: "1" },
    limitArg(),
  ],
  ["нет name", "describe_type", {}, missingArg("name")],
  ["нет id", "read_object", { type: "Т" }, missingArg("id")],
  ["неизвестное имя", "drop_object", { q: "a" }, unknownTool("drop_object")],
];

for (const [title, name, args, text] of invalidCalls) {
  test(`неверный вызов не уходит в сервис: ${title}`, async () => {
    const { client, requests } = fakeClient();

    const result = await executeTool(name, args, client);

    assert.deepEqual(result, { text, isError: true });
    assert.equal(requests.length, 0);
  });
}

test("фразы отказов совпадают с постановкой", () => {
  assert.equal(
    missingArg("q"),
    "Неверный вызов инструмента. Не передан аргумент q.",
  );
  assert.equal(
    stringArg("q"),
    "Неверный вызов инструмента. Аргумент q должен быть строкой.",
  );
  assert.equal(
    limitArg(),
    "Неверный вызов инструмента. Аргумент limit должен быть целым числом.",
  );
  assert.equal(
    objectArg("header"),
    "Неверный вызов инструмента. Аргумент header должен быть объектом.",
  );
  assert.equal(
    unknownTool("x"),
    "Неверный вызов инструмента. Неизвестный инструмент x.",
  );
});

test("описание регистра — GET /register с name", async () => {
  const { client, requests } = fakeClient();
  assert.deepEqual(await executeTool("describe_register", { name: "РегистрСведений.КурсыВалют" }, client), { text: OK_TEXT, isError: false });
  assert.deepEqual(requests, [{ method: "GET", path: "/register", query: [["name", "РегистрСведений.КурсыВалют"]] }]);
});

test("срез собирает name, date и отбор по порядку", async () => {
  const { client, requests } = fakeClient();
  await executeTool("read_register_slice", { name: "Р", date: "2026-10-29", filter: { Номенклатура: "u", Количество: 2, Флаг: true, Ложь: false, Составное: { type: "CatalogRef.А", value: "v" } } }, client);
  await executeTool("read_register_slice", { name: "Р", filter: { Валюта: "u" } }, client);
  await executeTool("read_register_slice", { name: "Р" }, client);
  assert.deepEqual(requests, [
    { method: "GET", path: "/register/slice", query: [["name", "Р"], ["date", "2026-10-29"], ["Номенклатура", "u"], ["Количество", "2"], ["Флаг", "true"], ["Ложь", "false"], ["Составное", '{"type":"CatalogRef.А","value":"v"}']] },
    { method: "GET", path: "/register/slice", query: [["name", "Р"], ["Валюта", "u"]] },
    { method: "GET", path: "/register/slice", query: [["name", "Р"]] },
  ]);
});

test("история без date", async () => {
  const { client, requests } = fakeClient();
  await executeTool("read_register_history", { name: "Р", filter: { Валюта: "u" } }, client);
  await executeTool("read_register_history", { name: "Р" }, client);
  assert.deepEqual(requests, [
    { method: "GET", path: "/register/history", query: [["name", "Р"], ["Валюта", "u"]] },
    { method: "GET", path: "/register/history", query: [["name", "Р"]] },
  ]);
});

const invalidRegisterCalls: Array<[string, unknown, string]> = [
  ["describe_register", {}, missingArg("name")],
  ["describe_register", { name: 1 }, stringArg("name")],
  ...[null, [1], undefined].map((value): [string, unknown, string] => ["read_register_slice", { name: "Р", filter: { А: value } }, "Неверный вызов инструмента. Значение отбора А должно быть строкой, числом, булевым или объектом."]),
  ...["name", "date"].flatMap((key) => ["read_register_slice", "read_register_history"].map((tool): [string, unknown, string] => [tool, { name: "Р", filter: { [key]: "x" } }, `Неверный вызов инструмента. Ключ отбора ${key} совпадает с параметром запроса.`])),
  ["read_register_slice", { name: "Р", filter: [] }, objectArg("filter")],
  ["read_register_slice", { name: "Р", date: 1 }, stringArg("date")],
  ["read_register_slice", { date: 1, filter: [] }, missingArg("name")],
  ["read_register_slice", { name: "Р", date: 1, filter: [] }, stringArg("date")],
];

for (const [index, [name, args, text]] of invalidRegisterCalls.entries()) {
  test(`неверный вызов регистра не уходит в сервис: ${index}`, async () => {
    const { client, requests } = fakeClient();
    assert.deepEqual(await executeTool(name, args, client), { text, isError: true });
    assert.equal(requests.length, 0);
  });
}

test("изменяющие инструменты отклоняются без обращения к сервису", async () => {
  const { client, requests } = fakeClient();
  assert.deepEqual(await executeTool("create_object", {}, client), {
    text: unknownTool("create_object"),
    isError: true,
  });
  assert.deepEqual(await executeTool("write_register_record", {}, client), {
    text: unknownTool("write_register_record"),
    isError: true,
  });
  assert.equal(requests.length, 0);
});
