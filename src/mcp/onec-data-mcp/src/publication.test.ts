import assert from "node:assert/strict";
import test from "node:test";

import { loadPublication, StartupError } from "./publication.ts";

test("берёт адрес, пользователя и пароль из окружения", () => {
  assert.deepEqual(
    loadPublication({
      ONEC_DATA_URL: " http://127.0.0.1:9/demo/hs/objects/ ",
      ONEC_DATA_USER: "Иван",
      ONEC_DATA_PASSWORD: "секрет",
    }),
    { url: "http://127.0.0.1:9/demo/hs/objects", user: "Иван", password: "секрет" },
  );
});

test("пароль необязателен", () => {
  assert.equal(
    loadPublication({ ONEC_DATA_URL: "http://127.0.0.1:9", ONEC_DATA_USER: "Иван" })
      .password,
    "",
  );
});

test("без адреса и пользователя называет переменные и не раскрывает пароль", () => {
  assert.throws(
    () => loadPublication({ ONEC_DATA_PASSWORD: "секрет" }),
    (error: unknown) => {
      assert.ok(error instanceof StartupError);
      assert.equal(
        error.message,
        "Не заданы переменные окружения: ONEC_DATA_URL, ONEC_DATA_USER.",
      );
      return true;
    },
  );
});
