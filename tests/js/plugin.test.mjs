// tests/js/plugin.test.mjs —— node --test（无第三方依赖）
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, resolve, delimiter } from "node:path";
import { fileURLToPath } from "node:url";

import {
  sessionEnabled, routeOf, QMEMORY_MARK, version, projectDbExists,
  projectRootOf, userTextOf, Config, apply, QMEMORY_SOURCE,
} from "../../qmemory/plugin/lib/index.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, "..", "..");

function _python() {
  for (const cmd of [process.env.QMEMORY_TEST_PYTHON, "python", "python3"].filter(Boolean)) {
    const r = spawnSync(cmd, ["--version"], { encoding: "utf8" });
    if (!r.error && r.status === 0) return cmd;
  }
  return "";
}
const PY = _python();

function _userEvent(text) {
  return {
    type: "user/message",
    data: { source: { kind: "user" }, content: [{ type: "text", text }] },
  };
}

function _harness(agentId) {
  const injected = [];
  let handler = null;
  const agent = {
    id: agentId,
    inject(msg) { injected.push(msg); },
  };
  const ctx = {
    agents: {
      get(id) { return id === agentId ? agent : undefined; },
      list() { return [agent]; },
    },
    on(name, fn) {
      if (name === "session/event") handler = fn;
      return () => {};
    },
    effect(fn) {
      const cleanup = fn();
      return () => { if (typeof cleanup === "function") cleanup(); };
    },
  };
  return {
    agent, ctx, injected,
    emit(session, event) {
      if (!handler) throw new Error("no session/event handler bound");
      handler(session, event);
    },
  };
}

async function _waitFor(fn, ms = 8000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    if (fn()) return true;
    await new Promise(r => setTimeout(r, 100));
  }
  return false;
}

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
  assert.equal(QMEMORY_SOURCE, "qmemory");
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

test("项目根：向上找 .qmemory 项目域；没有则就是 cwd", () => {
  const d = mkdtempSync(join(tmpdir(), "qmroot-"));
  const sub = join(d, "x", "y");
  mkdirSync(sub, { recursive: true });
  assert.equal(projectRootOf(sub), sub);
  mkdirSync(join(d, ".qmemory"), { recursive: true });
  writeFileSync(join(d, ".qmemory", "qMemory.db"), "", "utf8");
  assert.equal(projectRootOf(sub), d);
  assert.equal(projectRootOf(""), "");
});

test("开关：最近的 AGENTS.md 说了算（子目录没标记就不继承父目录）", () => {
  const d = mkdtempSync(join(tmpdir(), "qmnearest-"));
  const sub = join(d, "child");
  mkdirSync(sub, { recursive: true });
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  writeFileSync(join(sub, "AGENTS.md"), "# no marker\n", "utf8");
  assert.equal(sessionEnabled({ header: { cwd: sub } }, Date.now()), false);
});

test("userTextOf：只取用户文本，排掉自动注入 / system-reminder / 模型消息", () => {
  assert.equal(userTextOf({ data: { source: { kind: "user" }, content: [{ type: "text", text: "你好" }] } }), "你好");
  assert.equal(userTextOf({ data: { source: { kind: "user" }, content: "【qMemory 注入（自动·非用户提问）】\n…" } }), "");
  assert.equal(userTextOf({ data: { source: { kind: "user" }, content: "<system-reminder>…</system-reminder>" } }), "");
  assert.equal(userTextOf({ data: { source: { kind: "model" }, content: [{ type: "text", text: "x" }] } }), "");
  assert.equal(userTextOf({ data: { source: { kind: "qmemory" }, content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\n…" }] } }), "");
  assert.equal(userTextOf(null), "");
});

test("Config：有 DSH 安装时提供原生 schema，并兼容旧的 {root,python,enabled} 配置", () => {
  if (!Config) return;   // 普通 node 环境没有 DSH 安装：退化为无 schema，功能不受影响
  assert.equal(Config[Symbol.for("schemastery")], true);
  const ok = Config["~standard"].validate({ root: ".", python: "python", enabled: true });
  assert.equal(ok.issues, undefined);
  assert.equal(ok.value.gate, true);
  assert.equal(ok.value.timeoutMs, 8000);
  assert.ok(Config["~standard"].validate({ timeoutMs: "x" }).issues.length > 0);
});

test("正常注入：brief/gate 仍作为用户消息进入会话日志（模型与回放可见）",
  { skip: PY ? false : "python 不在 PATH" }, async () => {
  const d = mkdtempSync(join(tmpdir(), "qminject-"));
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  const old = process.env.PYTHONPATH;
  process.env.PYTHONPATH = [REPO, old].filter(Boolean).join(delimiter);
  const h = _harness("inject-session");
  try {
    apply(h.ctx, { root: ".", python: PY, timeoutMs: 8000 });
    h.emit({ id: "inject-session", header: { cwd: d } }, _userEvent("测试隐藏注入"));
    assert.equal(await _waitFor(() =>
      h.injected.some(m => m.content[0].text.includes("【qMemory brief】")) &&
      h.injected.some(m => m.content[0].text.includes("【qMemory 回想】"))), true);
    assert.ok(h.injected.every(m => m.content[0].text.startsWith("【qMemory 注入（自动·非用户提问）】")));
    assert.ok(h.injected.every(m => m.source.kind === "qmemory"));   // 不进 pending steering 列表
    assert.equal(existsSync(join(d, ".qmemory", "brief_sent.json")), true);
    assert.equal(existsSync(join(d, ".qmemory", "qmemory_plugin.log")), true);
  } finally {
    if (old === undefined) delete process.env.PYTHONPATH;
    else process.env.PYTHONPATH = old;
    apply(_harness("reset").ctx, { python: "python" });
  }
});

test("Client 隐藏定义：exclusive 认领正常注入，保留失败告警与真实用户消息", async () => {
  const prevWindow = globalThis.window;
  let loaded = null;
  globalThis.window = { __ModuleLoader__: { load(def) { loaded = def; } } };
  try {
    await import("../../qmemory/plugin/client.js");
    assert.equal(loaded.id, "dsh-plugin-qMemory");
    const plugin = loaded.factory();
    assert.deepEqual(plugin.inject, ["uiConversation", "slots"]);
    let registered = null;
    const slotRegistrations = [];
    plugin.apply({
      uiConversation: { events: { register(def) { registered = def; return () => {}; } } },
      slots: {
        inject(name, fn) { if (name === "conversation.chat.node") fn(); return () => {}; },
        register(opts, component) { slotRegistrations.push({ opts, component }); return () => {}; },
      },
    });
    assert.equal(registered.target, "chat");
    const node = registered.buildViewNode({
      key: "qmemory:m1", id: "m1",
      start: { event: { seq: 7 }, location: { kind: "turn" } },
      matches: [],
    });
    assert.equal(node.kind, "qmemory-hidden-injection");
    assert.equal(node.visibility, "hidden");
    assert.equal(node.key, "qmemory:m1");
    assert.equal(node.target, "chat");
    assert.equal(slotRegistrations.length, 1);
    assert.equal(slotRegistrations[0].opts.name, "conversation.chat.node");
    assert.equal(slotRegistrations[0].opts.key, "qmemory-hidden-injection");
    assert.equal(slotRegistrations[0].component(), null);
    const injectEvent = {
      type: "user/message",
      data: { id: "m1", source: { kind: "qmemory" }, content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\n【qMemory 回想】…" }] },
    };
    const hit = registered.match(injectEvent);
    assert.equal(hit.exclusive, true);
    assert.equal(hit.id, "m1");
    assert.equal(hit.role, "start");
    assert.equal(registered.match(_userEvent("真实用户消息")), null);
    assert.equal(registered.match({
      type: "user/message",
      data: { id: "m-old", source: { kind: "user" }, content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\n旧版注入" }] },
    }).exclusive, true);
    assert.equal(registered.match({
      type: "user/message",
      data: { id: "m2", source: { kind: "user" }, content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\nqMemory 子进程运行失败" }] },
    }), null);
  } finally {
    if (prevWindow === undefined) delete globalThis.window;
    else globalThis.window = prevWindow;
  }
});

test("失败反馈：子进程失败只提示一次，且不把 brief 记为已发", async () => {
  const d = mkdtempSync(join(tmpdir(), "qmfail-"));
  mkdirSync(join(d, ".qmemory"), { recursive: true });
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  const h = _harness("fail-session");
  try {
    apply(h.ctx, { root: ".", python: join(d, "no-such-python.exe") });
    const session = { id: "fail-session", header: { cwd: d } };
    const event = _userEvent("hello");
    h.emit(session, event);
    assert.equal(await _waitFor(() => h.injected.some(m => m.content[0].text.includes("qMemory 子进程运行失败")), 3000), true);
    assert.equal(h.injected.find(m => m.content[0].text.includes("qMemory 子进程运行失败")).source.kind, "user");
    assert.equal(h.injected.filter(m => m.content[0].text.includes("qMemory 子进程运行失败")).length, 1);
    assert.equal(existsSync(join(d, ".qmemory", "brief_sent.json")), false);
    h.emit(session, event);
    await new Promise(r => setTimeout(r, 200));
    assert.equal(h.injected.filter(m => m.content[0].text.includes("qMemory 子进程运行失败")).length, 1);
  } finally {
    apply(_harness("reset").ctx, { python: "python" });
  }
});
