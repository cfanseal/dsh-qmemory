// tests/js/plugin.test.mjs —— node --test（无第三方依赖）
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { sessionEnabled, routeOf, QMEMORY_MARK, version, projectDbExists } from "../../qmemory/plugin/lib/index.js";

test("QM-12：fail-closed —— 没 cwd / 空 session 都返回 false", () => {
  assert.equal(sessionEnabled(null), false);
  assert.equal(sessionEnabled({}), false);
  assert.equal(sessionEnabled({ header: {} }), false);
  assert.equal(sessionEnabled({ header: { cwd: "" } }), false);
});

test("QM-38/29：有 AGENTS.md + 开关标记 → 启用；缓存 5s", () => {
  const d = mkdtempSync(join(tmpdir(), "qmplugin-"));
  const sub = join(d, "a", "b");
  mkdirSync(sub, { recursive: true });
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  assert.equal(sessionEnabled({ header: { cwd: sub } }, Date.now()), true);
  // 未带标记的目录 → false
  const d2 = mkdtempSync(join(tmpdir(), "qmplugin-"));
  writeFileSync(join(d2, "AGENTS.md"), "# no marker\n", "utf8");
  assert.equal(sessionEnabled({ header: { cwd: d2 } }, Date.now()), false);
});

test("routeOf：没有 cwd → enabled=false", () => {
  const r = routeOf({});
  assert.equal(r.enabled, false);
  assert.equal(r.cwd, "");
});

test("QM-34：开关常量是 <!-- qMemory:on -->", () => {
  assert.equal(QMEMORY_MARK, "<!-- qMemory:on -->");
  assert.match(version, /^\d+\.\d+\.\d+$/);
});

test("QM-32：job tick 只在有 .qmemory/qMemory.db 的项目里跑", () => {
  const d = mkdtempSync(join(tmpdir(), "qmtick-"));
  assert.equal(projectDbExists(d), false);
  mkdirSync(join(d, ".qmemory"), { recursive: true });
  writeFileSync(join(d, ".qmemory", "qMemory.db"), "", "utf8");
  const sub = join(d, "x", "y");
  mkdirSync(sub, { recursive: true });
  assert.equal(projectDbExists(sub), true);
});
