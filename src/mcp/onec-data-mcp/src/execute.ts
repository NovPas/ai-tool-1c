import type { ServiceClient, ServiceRequest, ToolResult } from "./client.ts";

const PREFIX = "Неверный вызов инструмента. ";

export function missingArg(name: string): string {
  return `${PREFIX}Не передан аргумент ${name}.`;
}

export function stringArg(name: string): string {
  return `${PREFIX}Аргумент ${name} должен быть строкой.`;
}

export function limitArg(): string {
  return `${PREFIX}Аргумент limit должен быть целым числом.`;
}

export function objectArg(name: string): string {
  return `${PREFIX}Аргумент ${name} должен быть объектом.`;
}

export function unknownTool(name: string): string {
  return `${PREFIX}Неизвестный инструмент ${name}.`;
}

export function filterValueArg(key: string): string {
  return `${PREFIX}Значение отбора ${key} должно быть строкой, числом, булевым или объектом.`;
}

export function filterKeyArg(key: string): string {
  return `${PREFIX}Ключ отбора ${key} совпадает с параметром запроса.`;
}

type Args = Record<string, unknown>;
type Built = { request: ServiceRequest } | { error: string };

type GetSpec = {
  path: "/types" | "/type" | "/search" | "/object" | "/register";
  strings: string[];
  withLimit: boolean;
};

const GET_TOOLS: Record<string, GetSpec> = {
  describe_register: { path: "/register", strings: ["name"], withLimit: false },
  find_types: { path: "/types", strings: ["q"], withLimit: true },
  describe_type: { path: "/type", strings: ["name"], withLimit: false },
  find_objects: { path: "/search", strings: ["type", "q"], withLimit: true },
  read_object: { path: "/object", strings: ["type", "id"], withLimit: false },
};

function asArgs(args: unknown): Args {
  return typeof args === "object" && args !== null && !Array.isArray(args)
    ? (args as Args)
    : {};
}

function has(args: Args, name: string): boolean {
  return Object.hasOwn(args, name);
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function buildGet(spec: GetSpec, args: Args): Built {
  const query: Array<[string, string]> = [];
  for (const name of spec.strings) {
    if (!has(args, name)) {
      return { error: missingArg(name) };
    }
    const value = args[name];
    if (typeof value !== "string") {
      return { error: stringArg(name) };
    }
    query.push([name, value]);
  }
  if (spec.withLimit && has(args, "limit")) {
    const limit = args.limit;
    if (typeof limit !== "number" || !Number.isInteger(limit)) {
      return { error: limitArg() };
    }
    query.push(["limit", String(limit)]);
  }
  return { request: { method: "GET", path: spec.path, query } };
}

function buildRegisterGet(
  path: "/register/slice" | "/register/history",
  args: Args,
  withDate: boolean,
): Built {
  const built = buildGet({ path: "/register", strings: ["name"], withLimit: false }, args);
  if ("error" in built) {
    return built;
  }
  const query = built.request.query;
  if (withDate && has(args, "date")) {
    if (typeof args.date !== "string") {
      return { error: stringArg("date") };
    }
    query.push(["date", args.date]);
  }
  if (has(args, "filter")) {
    if (!isPlainObject(args.filter)) {
      return { error: objectArg("filter") };
    }
    for (const [key, value] of Object.entries(args.filter)) {
      if (key === "name" || key === "date") {
        return { error: filterKeyArg(key) };
      }
      let encoded: string;
      if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
        encoded = String(value);
      } else if (isPlainObject(value)) {
        encoded = JSON.stringify(value);
      } else {
        return { error: filterValueArg(key) };
      }
      query.push([key, encoded]);
    }
  }
  return { request: { method: "GET", path, query } };
}

export async function executeTool(
  name: string,
  args: unknown,
  client: ServiceClient,
): Promise<ToolResult> {
  const input = asArgs(args);
  let built: Built;
  if (Object.hasOwn(GET_TOOLS, name)) {
    built = buildGet(GET_TOOLS[name]!, input);
  } else if (name === "read_register_slice") {
    built = buildRegisterGet("/register/slice", input, true);
  } else if (name === "read_register_history") {
    built = buildRegisterGet("/register/history", input, false);
  } else {
    built = { error: unknownTool(name) };
  }
  if ("error" in built) {
    return { text: built.error, isError: true };
  }
  return client.request(built.request);
}
