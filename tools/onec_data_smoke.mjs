#!/usr/bin/env node

import { Client } from "../src/mcp/onec-data-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../src/mcp/onec-data-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import { InMemoryTransport } from "../src/mcp/onec-data-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js";

import { createServiceClient } from "../src/mcp/onec-data-mcp/dist/client.js";
import { loadPublication } from "../src/mcp/onec-data-mcp/dist/publication.js";
import { createMcpServer } from "../src/mcp/onec-data-mcp/dist/server.js";

const EXPECTED_TOOLS = [
  "find_types",
  "describe_type",
  "find_objects",
  "read_object",
  "describe_register",
  "read_register_slice",
  "read_register_history",
];

function responseText(result, name) {
  const text = result.content?.find((item) => item.type === "text")?.text;
  if (result.isError || typeof text !== "string") {
    throw new Error(`${name}: ${text ?? "MCP не вернул текстовый ответ"}`);
  }
  return text;
}

function responseJson(result, name) {
  const text = responseText(result, name);
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`${name}: ответ не является JSON`);
  }
}

async function call(client, name, args) {
  return responseJson(await client.callTool({ name, arguments: args }), name);
}

const publication = loadPublication(process.env);
const client = new Client({ name: "onec-data-smoke", version: "1.0.0" });
const useStdio = process.argv.includes("--stdio");
let server;

try {
  if (useStdio) {
    const transport = new StdioClientTransport({
      command: "node",
      args: ["--env-file=.kilo/onec-data.env", "src/mcp/onec-data-mcp/dist/index.js"],
      cwd: process.cwd(),
      stderr: "pipe",
    });
    await client.connect(transport);
  } else {
    const service = createServiceClient(publication);
    server = createMcpServer(service);
    const [serverSide, clientSide] = InMemoryTransport.createLinkedPair();
    await Promise.all([server.connect(serverSide), client.connect(clientSide)]);
  }

  const listed = await client.listTools();
  const names = listed.tools.map((tool) => tool.name).sort();
  const expected = [...EXPECTED_TOOLS].sort();
  if (JSON.stringify(names) !== JSON.stringify(expected)) {
    throw new Error(`Неверный набор MCP-инструментов: ${names.join(", ")}`);
  }
  for (const tool of listed.tools) {
    if (tool.annotations?.readOnlyHint !== true || tool.annotations?.destructiveHint !== false) {
      throw new Error(`${tool.name}: отсутствуют обязательные read-only аннотации`);
    }
  }

  const catalogs = await call(client, "find_types", { q: "Справочник.", limit: 100 });
  const candidates = [...(catalogs.items ?? [])].sort((left, right) => {
    const preferred = "Справочник.Номенклатура";
    return Number(right.name === preferred) - Number(left.name === preferred);
  });
  const query = process.env.ONEC_DATA_OBJECT_QUERY?.trim() || "а";
  let selectedType;
  let selectedObject;
  for (const candidate of candidates) {
    const found = await call(client, "find_objects", { type: candidate.name, q: query, limit: 1 });
    if (found.items?.length > 0) {
      selectedType = candidate;
      selectedObject = found.items[0];
      break;
    }
  }
  if (!selectedType || !selectedObject) {
    throw new Error(`Не найден объект справочника по строке ${JSON.stringify(query)}; задайте ONEC_DATA_OBJECT_QUERY`);
  }
  await call(client, "describe_type", { name: selectedType.name });
  await call(client, "read_object", { type: selectedType.name, id: selectedObject.id });

  const registers = await call(client, "find_types", { q: "РегистрСведений.", limit: 100 });
  let selectedRegister;
  for (const candidate of registers.items ?? []) {
    const description = await call(client, "describe_register", { name: candidate.name });
    if (description.operations?.slice?.allowed && description.operations?.history?.allowed) {
      selectedRegister = candidate;
      break;
    }
  }
  if (!selectedRegister) {
    throw new Error("Не найден доступный периодический независимый регистр сведений");
  }
  const slice = await call(client, "read_register_slice", { name: selectedRegister.name });
  const history = await call(client, "read_register_history", { name: selectedRegister.name });

  process.stdout.write(`${JSON.stringify({
    status: "ok",
    transport: useStdio ? "stdio" : "in-memory",
    tools: names,
    object: { type: selectedType.name, id: selectedObject.id },
    register: selectedRegister.name,
    sliceItems: slice.items?.length ?? 0,
    historyItems: history.items?.length ?? 0,
  }, null, 2)}\n`);
} finally {
  await client.close().catch(() => undefined);
  await server?.close().catch(() => undefined);
}
