import assert from "node:assert/strict";
import { test } from "node:test";

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";

import type { ServiceClient, ServiceRequest } from "./client.ts";
import { missingArg } from "./execute.ts";
import {
  READ_ANNOTATIONS,
  SERVER_INSTRUCTIONS,
  SERVER_NAME,
  SERVER_VERSION,
  createMcpServer,
} from "./server.ts";

const TOOL_NAMES = [
  "find_types",
  "describe_type",
  "find_objects",
  "read_object",
  "describe_register",
  "read_register_slice",
  "read_register_history",
];

function fakeClient(text = "{}", isError = false) {
  const requests: ServiceRequest[] = [];
  const client: ServiceClient = {
    async request(input) {
      requests.push(input);
      return { text, isError };
    },
  };
  return { client, requests };
}

async function connect(service: ServiceClient) {
  const server = createMcpServer(service);
  const [serverSide, clientSide] = InMemoryTransport.createLinkedPair();
  const client = new Client({ name: "test", version: "0.0.0" });
  await Promise.all([server.connect(serverSide), client.connect(clientSide)]);
  return {
    client,
    async close() {
      await client.close();
      await server.close();
    },
  };
}

test("сервер использует новое имя и read-only инструкцию", async () => {
  assert.equal(SERVER_NAME, "onec-data-mcp");
  assert.equal(SERVER_VERSION, "1.0.0");
  assert.match(SERVER_INSTRUCTIONS, /Read-only/);
  const { client, close } = await connect(fakeClient().client);
  try {
    assert.equal(client.getServerVersion()?.name, "onec-data-mcp");
    assert.equal(client.getInstructions(), SERVER_INSTRUCTIONS);
  } finally {
    await close();
  }
});

test("публикует только семь read-only инструментов", async () => {
  const { client, close } = await connect(fakeClient().client);
  try {
    const { tools } = await client.listTools();
    assert.deepEqual(tools.map((tool) => tool.name).sort(), [...TOOL_NAMES].sort());
    assert.ok(!tools.some((tool) => tool.name === "create_object"));
    assert.ok(!tools.some((tool) => tool.name === "write_register_record"));
    for (const tool of tools) {
      assert.deepEqual(tool.annotations, READ_ANNOTATIONS, tool.name);
    }
  } finally {
    await close();
  }
});

test("find_types передаёт один GET и возвращает ответ как есть", async () => {
  const response = '{"items":[],"hasMore":false}';
  const { client: service, requests } = fakeClient(response);
  const { client, close } = await connect(service);
  try {
    const result = await client.callTool({ name: "find_types", arguments: { q: "цен", limit: 5 } });
    assert.deepEqual(result.content, [{ type: "text", text: response }]);
    assert.deepEqual(requests, [{ method: "GET", path: "/types", query: [["q", "цен"], ["limit", "5"]] }]);
  } finally {
    await close();
  }
});

test("неверный вызов не обращается к 1С", async () => {
  const { client: service, requests } = fakeClient();
  const { client, close } = await connect(service);
  try {
    const result = await client.callTool({ name: "find_types", arguments: {} });
    assert.deepEqual(result.content, [{ type: "text", text: missingArg("q") }]);
    assert.equal(result.isError, true);
    assert.equal(requests.length, 0);
  } finally {
    await close();
  }
});

test("ресурс типов использует новое URI", async () => {
  const response = '{"items":[],"hasMore":false}';
  const { client: service, requests } = fakeClient(response);
  const { client, close } = await connect(service);
  try {
    const { resources } = await client.listResources();
    assert.equal(resources.length, 1);
    assert.equal(resources[0]?.uri, "onec-data://types");
    const result = await client.readResource({ uri: "onec-data://types" });
    assert.deepEqual(result.contents, [{ uri: "onec-data://types", mimeType: "application/json", text: response }]);
    assert.deepEqual(requests, [{ method: "GET", path: "/types", query: [["q", "."], ["limit", "100"]] }]);
  } finally {
    await close();
  }
});
