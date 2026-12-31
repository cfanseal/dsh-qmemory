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
import { runQmemory, parseEnvelope } from "../../qmemory/plugin/lib/runner.js";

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
  const tools = [];
  const commands = [];
  const hooks = {};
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
    tools: {
      register(def) { tools.push(def); return () => {}; },
    },
    commands: {
      register(def) { commands.push(def); return () => {}; },
    },
    on(name, fn) {
      if (name === "session/event") handler = fn;
      hooks[name] = fn;
      return () => {};
    },
    effect(fn) {
      const cleanup = fn();
      return () => { if (typeof cleanup === "function") cleanup(); };
    },
  };
  return {
    agent, ctx, injected, tools, commands, hooks,
    emit(session, event) {
      if (!handler) throw new Error("no session/event handler bound");
      handler(session, event);
    },
    preExecute(exec, next = () => "allowed") {
      if (!hooks["tools/pre-execute"]) throw new Error("no tools/pre-execute handler bound");
      return hooks["tools/pre-execute"](exec, next);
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
  assert.equal(ok.value.showTurnBar, "actionable");
  assert.equal(ok.value.writePolicy, "ask");
  assert.equal(ok.value.gateMaxTokens, 0);
  assert.ok(Config["~standard"].validate({ timeoutMs: "x" }).issues.length > 0);
});

test("正常注入：brief/gate 仍作为用户消息进入会话日志（模型与回放可见）",
  { skip: PY ? false : "python 不在 PATH" }, async () => {
  const d = mkdtempSync(join(tmpdir(), "qminject-"));
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  const old = process.env.PYTHONPATH;
  process.env.PYTHONPATH = [REPO, old].filter(Boolean).join(delimiter);
  const init = spawnSync(PY, ["-m", "qmemory", "init"], {
    cwd: d, encoding: "utf8", env: process.env,
  });
  assert.equal(init.status, 0, init.stderr);
  const h = _harness("inject-session");
  try {
    apply(h.ctx, { root: ".", python: PY, timeoutMs: 8000 });
    h.emit({ id: "inject-session", header: { cwd: d } }, _userEvent("测试隐藏注入"));
    assert.equal(await _waitFor(() =>
      h.injected.some(m => m.content[0].text.includes("【qMemory brief】")) &&
      h.injected.some(m => m.content[0].text.includes("【qMemory 回想】"))), true);
    assert.ok(h.injected.every(m => m.content[0].text.startsWith("【qMemory 注入（自动·非用户提问）】")));
    assert.ok(h.injected.every(m => m.source.kind === "qmemory"));   // 不进 pending steering 列表
    assert.ok(h.injected.every(m => {
      const meta = m.source.metadata;
      return meta && typeof meta === "object" &&
        Array.isArray(meta.refs) && typeof meta.due === "number" &&
        typeof meta.impacts === "number" && typeof meta.version === "string" &&
        (meta.form === "brief" || meta.form === "gate");
    }));
    assert.ok(h.injected.every(m => m.source.metadata.showTurnBar === "actionable"));
    assert.equal(existsSync(join(d, ".qmemory", "brief_sent.json")), true);
    assert.equal(existsSync(join(d, ".qmemory", "qmemory_plugin.log")), true);
    assert.deepEqual(h.tools.map(t => t.name).sort(), [
      "qmemory_add", "qmemory_archive", "qmemory_audit", "qmemory_calibration",
      "qmemory_delete", "qmemory_get", "qmemory_report", "qmemory_restore",
      "qmemory_review", "qmemory_review_queue", "qmemory_revise",
      "qmemory_search", "qmemory_use",
    ]);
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
    await import("../../qmemory/plugin/client.js?bar=1");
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
    assert.equal(slotRegistrations.length, 2);
    assert.equal(slotRegistrations[0].opts.name, "conversation.chat.node");
    assert.equal(slotRegistrations[0].opts.key, "qmemory-hidden-injection");
    assert.equal(slotRegistrations[1].opts.key, "qmemory-memory-bar");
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

test("A8：actionable 记忆条只在 due/impacts 非空时显示；off/always 可配；仍为 exclusive", async () => {
  const prevWindow = globalThis.window;
  let loaded = null;
  globalThis.window = { __ModuleLoader__: { load(def) { loaded = def; } } };
  try {
    await import("../../qmemory/plugin/client.js");
    const plugin = loaded.factory();
    let registered = null;
    plugin.apply({
      uiConversation: { events: { register(def) { registered = def; return () => {}; } } },
      slots: {
        inject(name, fn) { if (name === "conversation.chat.node") fn(); return () => {}; },
        register() { return () => {}; },
      },
    });
    const PREFIX = "【qMemory 注入（自动·非用户提问）】";
    const event = (metadata) => ({
      type: "user/message",
      data: {
        id: "m-bar",
        source: { kind: "qmemory", metadata },
        content: [{ type: "text", text: PREFIX + "\n【qMemory 回想】…" }],
      },
    });
    const view = (ev) => registered.buildViewNode({
      key: "qmemory:m-bar", id: "m-bar",
      start: { event: ev, location: { kind: "turn" } },
      matches: [],
    });
    const meta = { form: "gate", refs: ["a"], due: 2, impacts: 1, version: "0.6.0" };
    const bar = view(event({ ...meta, showTurnBar: "actionable" }));
    assert.equal(registered.match(event(meta)).exclusive, true);
    assert.equal(bar.kind, "qmemory-memory-bar");
    assert.equal(bar.visibility, "visible");
    assert.deepEqual(bar.data.metadata, { ...meta, showTurnBar: "actionable" });
    assert.equal(view(event({ ...meta, showTurnBar: "actionable", due: 0, impacts: 0 })).visibility, "hidden");
    assert.equal(view(event({ ...meta, showTurnBar: "off" })).visibility, "hidden");
    const always = view(event({ ...meta, showTurnBar: "always", due: 0, impacts: 0 }));
    assert.equal(always.kind, "qmemory-memory-bar");
    assert.equal(always.visibility, "visible");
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

test("A7：tools 注册、写工具 Host 侧审批、异步执行不改 DB 除非 tool 被调用",
  { skip: PY ? false : "python 不在 PATH" }, async () => {
  const d = mkdtempSync(join(tmpdir(), "qmtools-"));
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  const old = process.env.PYTHONPATH;
  process.env.PYTHONPATH = [REPO, old].filter(Boolean).join(delimiter);
  const h = _harness("tool-session");
  const tool = (name) => h.tools.find(t => t.name === name);
  const exec = { agent: { session: { header: { cwd: d } } } };
  try {
    apply(h.ctx, { root: ".", python: PY, timeoutMs: 8000 });
    const names = h.tools.map(t => t.name).sort();
    assert.deepEqual(names, [
      "qmemory_add", "qmemory_archive", "qmemory_audit", "qmemory_calibration",
      "qmemory_delete", "qmemory_get", "qmemory_report", "qmemory_restore",
      "qmemory_review", "qmemory_review_queue", "qmemory_revise",
      "qmemory_search", "qmemory_use",
    ]);
    for (const name of ["qmemory_add", "qmemory_review", "qmemory_revise",
      "qmemory_archive", "qmemory_restore", "qmemory_delete"]) {
      const decision = await h.preExecute({ name }, () => "allowed");
      assert.equal(decision.kind, "ask");
      assert.ok(decision.reason.includes("qMemory"));
      assert.ok(decision.displayReason.zh.includes("qMemory"));
    }
    assert.equal(await h.preExecute({ name: "qmemory_search" }, () => "allowed"), "allowed");
    assert.equal(await h.preExecute({ name: "qmemory_use" }, () => "allowed"), "allowed");
    // 仅触发审批：没有调用 execute，也就没有写库。
    assert.equal(existsSync(join(d, ".qmemory", "qMemory.db")), false);

    const added = await tool("qmemory_add").execute({
      claim: "测试工具写入的判断", as_of: "2026-12-20", falsified_by: "若出现反例",
    }, exec);
    assert.equal(added.ok, true, JSON.stringify(added));
    const key = added.data.node.key;
    assert.ok(key);
    const got = await tool("qmemory_get").execute({ key }, exec);
    assert.equal(got.ok, true, JSON.stringify(got));
    assert.equal(got.data.node.key, key);
    const found = await tool("qmemory_search").execute({ query: "工具写入", k: 3 }, exec);
    assert.equal(found.ok, true, JSON.stringify(found));
    assert.ok(found.data.some(x => x.key === key));
    const reviewed = await tool("qmemory_review").execute({
      key, decision: "supported", evidence: "工具证据",
    }, exec);
    assert.equal(reviewed.ok, true, JSON.stringify(reviewed));
    assert.equal(reviewed.data.verdict, "supported");
    const revised = await tool("qmemory_revise").execute({
      key, new_claim: "测试工具修订版", as_of: "2026-12-20", falsified_by: "若出现反例2",
    }, exec);
    assert.equal(revised.ok, true, JSON.stringify(revised));
    assert.ok(revised.data.new_key);
    const queue = await tool("qmemory_review_queue").execute({ today: "2026-12-30" }, exec);
    assert.equal(queue.ok, true, JSON.stringify(queue));
    assert.ok(queue.data.counts);
    const audit = await tool("qmemory_audit").execute({}, exec);
    assert.equal(audit.ok, true, JSON.stringify(audit));
    assert.equal(typeof audit.data.open_impacts, "number");
    const use = await tool("qmemory_use").execute({ key, outcome: "accepted" }, exec);
    assert.equal(use.ok, true, JSON.stringify(use));
    const report = await tool("qmemory_report").execute({ key, format: "md", redact: true }, exec);
    assert.equal(report.ok, true, JSON.stringify(report));
    assert.ok(report.data.markdown.includes("审计报告"));
    const cal = await tool("qmemory_calibration").execute({}, exec);
    assert.equal(cal.ok, true, JSON.stringify(cal));
    const newKey = revised.data.new_key;
    const arch = await tool("qmemory_archive").execute({
      key: newKey, reason: "工具归档",
    }, exec);
    assert.equal(arch.ok, true, JSON.stringify(arch));
    assert.equal(arch.data.stage, "retired");
    const rest = await tool("qmemory_restore").execute({ key: newKey }, exec);
    assert.equal(rest.ok, true, JSON.stringify(rest));
    assert.equal(rest.data.stage, "active");
    const del = await tool("qmemory_delete").execute({
      key: newKey, reason: "工具删除",
    }, exec);
    assert.equal(del.ok, true, JSON.stringify(del));
    assert.equal(del.data.archive_reason, "deleted: 工具删除");
  } finally {
    if (old === undefined) delete process.env.PYTHONPATH;
    else process.env.PYTHONPATH = old;
    apply(_harness("reset-tools").ctx, { python: "python" });
  }
});

test("A7：writePolicy=direct 是显式 opt-in；其他值仍 ask", async () => {
  const h = _harness("policy-session");
  apply(h.ctx, { python: "python", writePolicy: "direct" });
  assert.equal(await h.preExecute({ name: "qmemory_add" }, () => "allowed"), "allowed");
  apply(h.ctx, { python: "python", writePolicy: "bogus" });
  assert.equal((await h.preExecute({ name: "qmemory_add" }, () => "allowed")).kind, "ask");
  apply(_harness("reset-policy").ctx, { python: "python" });
});

test("DSH 命令 /qmemory：queue / report / ledger", { skip: PY ? false : "python 不在 PATH" }, async () => {
  const d = mkdtempSync(join(tmpdir(), "qmcmd-"));
  writeFileSync(join(d, "AGENTS.md"), "<!-- qMemory:on -->\n", "utf8");
  const old = process.env.PYTHONPATH;
  process.env.PYTHONPATH = [REPO, old].filter(Boolean).join(delimiter);
  const init = spawnSync(PY, ["-m", "qmemory", "init"], { cwd: d, encoding: "utf8", env: process.env });
  assert.equal(init.status, 0, init.stderr);
  const add = spawnSync(PY, ["-m", "qmemory", "add", "alpha 判断", "--key", "a",
    "--as-of", "2026-12-20", "--falsified-by", "反例"], { cwd: d, encoding: "utf8", env: process.env });
  assert.equal(add.status, 0, add.stderr);
  const h = _harness("cmd-session");
  try {
    apply(h.ctx, { root: ".", python: PY, timeoutMs: 8000 });
    const cmd = h.commands.find(c => c.name === "qmemory");
    assert.ok(cmd);
    const inv = (raw) => ({
      agent: { session: { header: { cwd: d } } },
      rawInput: raw,
      signal: new AbortController().signal,
    });
    const q = await cmd.handler(inv("queue"));
    assert.equal(q.kind, "success", JSON.stringify(q));
    assert.ok(q.text.includes("复核队列"));
    const r = await cmd.handler(inv("report --key a"));
    assert.equal(r.kind, "success", JSON.stringify(r));
    assert.ok(r.text.includes("审计报告"));
    const l = await cmd.handler(inv("ledger"));
    assert.equal(l.kind, "success", JSON.stringify(l));
    assert.equal(existsSync(join(d, "ledger", "index.html")), true);
    const bad = await cmd.handler(inv("nope"));
    assert.equal(bad.kind, "error");
  } finally {
    if (old === undefined) delete process.env.PYTHONPATH;
    else process.env.PYTHONPATH = old;
    apply(_harness("reset-cmd").ctx, { python: "python" });
  }
});

test("A7：异步 spawn 不阻塞事件循环；超时返回 timeout 而不是挂住",
  { skip: PY ? false : "python 不在 PATH" }, async () => {
  const d = mkdtempSync(join(tmpdir(), "qmrunner-"));
  mkdirSync(join(d, "qmemory"), { recursive: true });
  writeFileSync(join(d, "qmemory", "__init__.py"), "", "utf8");
  writeFileSync(join(d, "qmemory", "__main__.py"), "import time\ntime.sleep(5)\n", "utf8");
  let ticked = false;
  const timer = setTimeout(() => { ticked = true; }, 20);
  const started = Date.now();
  const result = await runQmemory({
    python: PY, args: ["brief"], cwd: d, timeoutMs: 200, env: process.env,
  });
  clearTimeout(timer);
  assert.equal(result.error, "timeout");
  assert.ok(Date.now() - started < 3000);
  assert.equal(ticked, true, "spawn 不应阻塞事件循环");
  assert.deepEqual(parseEnvelope('{"ok":true,"data":{"x":1},"error":null}').data, { x: 1 });
  assert.equal(parseEnvelope("not json").ok, false);
});
