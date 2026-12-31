// dsh-plugin-qMemory —— dsh-qMemory 的 DSH 薄壳插件（无第三方运行时依赖）
//
// 1) session/event 的 user/message：
//      → 跑 `python -m qmemory gate "<本轮问题>"`（cwd = 项目根）
//      → 把返回的「回想 + 一条规则」用 agent.inject 注入（source.kind = qmemory）
//        非 user 来源不会进入 Chat 的待处理 steering 列表；模型仍以 user 角色看到它
// 2) 每个会话首轮：跑 `python -m qmemory brief` 一次（幂等；落 <项目根>/.qmemory/brief_sent.json）
// 3) 会话开关：该会话 cwd 向上最近的 AGENTS.md 里有 `<!-- qMemory:on -->` 才启用
//    （qMemory 独立开关标记，项目侧只需要这一行，可用 QMEMORY_MARK 环境变量覆盖）
//    —— cwd 拿不到 / 异常 → fail-closed（不注入；QM-12）
//    —— gate 用 session cwd 作为子进程 cwd（按项目路由；QM-19）
//    —— QMEMORY_HARNESS 透传（harness 域；QM-34）
// 4) 日志与 brief 状态落在**会话所在项目**的 .qmemory/，不写进 profile 目录。
// 5) 配置 schema 由 DSH 安装自带的 Schemastery 构建；拿不到时退化为无 schema，功能不受影响。
// 6) 注入气泡只在聊天 UI 隐藏：Client 半壳用 exclusive 事件定义认领 qmemory 来源（以及旧版
//    user 来源 + 前缀）的消息；事件仍在会话日志里，模型照常看到，回放/fork 不受影响。
//
// 日志：<项目根>/.qmemory/qmemory_plugin.log
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync, appendFileSync, mkdirSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { randomUUID } from "node:crypto";
import { createRequire } from "node:module";
import { registerQmemoryApproval, registerQmemoryTools } from "./tools.js";
import { runQmemory } from "./runner.js";

export const name = "dsh-plugin-qMemory";
export const version = "0.11.0";
export const inject = ["agents", "tools", "commands"];

export const QMEMORY_MARK = process.env.QMEMORY_MARK || "<!-- qMemory:on -->";
export const QMEMORY_SOURCE = "qmemory";
const GATE_EVERY_MS = 1500;
const JOB_TICK_MS = 60000;
const TIMEOUT_MS = 8000;
const EN_CACHE_MS = 5000;

let ROOT = "";
let PY = "python";
let LOG = "";
let lastJobTickAt = 0;
const CFG = {
  enabled: true, gate: true, brief: true, inject: true, jobTick: true,
  gateEveryMs: GATE_EVERY_MS, jobTickMs: JOB_TICK_MS, timeoutMs: TIMEOUT_MS,
  showTurnBar: "actionable", writePolicy: "ask", gateMaxTokens: 0,
};
const _enCache = new Map();
const _briefSent = new Map();
const _gateAt = new Map();
const _warned = new Set();
const _runErrors = [];

/** 从运行中的 DSH 安装解析 Schemastery；不把宿主依赖塞进插件包。 */
function _loadZ() {
  const installs = [];
  if (process.env.DSH_INSTALL_DIR) installs.push(process.env.DSH_INSTALL_DIR);
  // Electron 宿主进程通常只有 resourcesPath；桌面版安装布局在 app.asar 内。
  if (process.resourcesPath) {
    installs.push(join(process.resourcesPath, "app.asar", "dsh", "node_modules", "@deepseek-ai", "dsh"));
  }
  for (const install of installs) {
    try {
      const req = createRequire(join(install, "package.json"));
      const mod = req("@deepseek-ai/schemastery");
      if (mod && (mod.default || mod)) return mod.default || mod;
    } catch (e) {
      /* 试下一个来源 */
    }
  }
  try {
    const mod = createRequire(import.meta.url)("@deepseek-ai/schemastery");
    return (mod && (mod.default || mod)) || null;
  } catch (e) {
    return null;
  }
}

const _z = _loadZ();
/** 配置 schema（DSH 插件页可读；字段都带默认值，旧配置保持兼容）。 */
export const Config = _z ? _z.object({
  enabled: _z.boolean().default(true).description("Master switch for this plugin row."),
  root: _z.string().default("").description("Fallback directory for the plugin startup log; '.' or empty disables it. Sessions without a workspace path are not injected."),
  python: _z.string().default("python").description("Python executable used to run qmemory."),
  gate: _z.boolean().default(true).description("Inject recall and one rule on each user message."),
  brief: _z.boolean().default(true).description("Send one brief per session per local day."),
  inject: _z.boolean().default(true).description("Allow injecting automatic memory messages."),
  jobTick: _z.boolean().default(true).description("Run due qmemory jobs while a session is active."),
  gateEveryMs: _z.number().default(GATE_EVERY_MS).description("Minimum milliseconds between gate calls in one session."),
  jobTickMs: _z.number().default(JOB_TICK_MS).description("Minimum milliseconds between job ticks."),
  timeoutMs: _z.number().default(TIMEOUT_MS).description("Timeout per qmemory subprocess in milliseconds; a first message may run up to three."),
  showTurnBar: _z.string().default("actionable").description("Collapsed memory bar: actionable (only when due/impact exists), always, or off."),
  writePolicy: _z.string().default("ask").description("DSH approval policy for qMemory write tools: ask (default) or direct (explicit opt-in)."),
  gateMaxTokens: _z.number().default(0).description("Optional approximate token budget for injected gate text; 0 disables."),
}) : undefined;

function _localDate() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function _log(s, cwd) {
  try {
    let file = "";
    if (cwd) {
      const root = projectRootOf(cwd);
      if (root) {
        const dir = join(root, ".qmemory");
        try { mkdirSync(dir, { recursive: true }); } catch (e) { /* 忽略 */ }
        file = join(dir, "qmemory_plugin.log");
      }
    }
    if (!file) file = LOG;
    if (file) appendFileSync(file, `${new Date().toISOString()} ${s}\n`, "utf8");
  } catch (e) {
    /* 忽略 */
  }
}

/** 纯函数：算这个 session 的路由（cwd + 是否启用）。导出给测试用。 */
export function routeOf(session) {
  const cwd = (session && session.header && session.header.cwd) || "";
  return { cwd: cwd || "", enabled: cwd ? sessionEnabled(session) : false };
}

/** 这个会话该不该启用（看会话 cwd 向上最近的 AGENTS.md 是否带开关标记）。 */
export function sessionEnabled(session, nowMs) {
  try {
    const cwd = (session && session.header && session.header.cwd) || "";
    if (!cwd) return false;                       // QM-12：fail-closed（原来 return true）
    const now = Number(nowMs || Date.now());
    const hit = _enCache.get(cwd);
    if (hit && now - hit.t < EN_CACHE_MS) return hit.ok;
    let ok = false;
    let d = cwd;
    for (let i = 0; i < 5 && d; i++) {
      try {
        const f = join(d, "AGENTS.md");
        if (existsSync(f)) {
          ok = readFileSync(f, "utf8").indexOf(QMEMORY_MARK) >= 0;
          break;
        }
      } catch (e) {
        /* 继续往上 */
      }
      const up = dirname(d);
      if (up === d) break;
      d = up;
    }
    _enCache.set(cwd, { t: now, ok });
    return ok;
  } catch (e) {
    return false;                                // QM-12：异常也 fail-closed
  }
}

/**
 * 项目根：镜像 qmemory.config.find_project_root —— 向上找带 .qmemory/{scope.json,qMemory.db}
 * 的最近目录；没有则就是 cwd（qmemory 自己也会在 cwd 建库）。拿不到 cwd → ""。
 * 导出给测试用。
 */
export function projectRootOf(cwd) {
  try {
    if (!cwd) return "";
    const start = resolve(cwd);
    let d = start;
    for (let i = 0; i < 7 && d; i++) {
      for (const f of ["qMemory.db", "qmemory.db", "scope.json"]) {
        if (existsSync(join(d, ".qmemory", f))) return d;
      }
      const up = dirname(d);
      if (up === d) break;
      d = up;
    }
    return start;
  } catch (e) {
    return "";
  }
}

/** 跑 python -m qmemory ...（cwd = 会话 cwd → 按项目路由；QM-19）。 */
function _run(args, timeoutMs, cwd) {
  try {
    const workdir = cwd || ROOT;
    if (!workdir) return "";
    const env = Object.assign({}, process.env);
    if (process.env.QMEMORY_HARNESS) env.QMEMORY_HARNESS = process.env.QMEMORY_HARNESS;
    const r = spawnSync(PY, ["-X", "utf8", "-m", "qmemory", ...args], {
      cwd: workdir,
      env,
      encoding: "utf8",
      timeout: timeoutMs || TIMEOUT_MS,
      windowsHide: true,
    });
    if (!r || r.error) {
      const code = (r && r.error && r.error.code) || "spawn";
      _runErrors.push({ cmd: args[0], code });
      _log(`run err ${args[0]} ${code}`, cwd);
      return "";
    }
    if (r.status !== 0) {
      const err = String(r.stderr || "").replace(/\s+/g, " ").trim().slice(0, 200);
      _runErrors.push({ cmd: args[0], code: `exit ${r.status}` });
      _log(`run fail ${args[0]} code=${r.status} ${err}`, cwd);
      return "";
    }
    return (r.stdout || "").trim();
  } catch (e) {
    _runErrors.push({ cmd: args[0], code: (e && e.code) || "exception" });
    _log(`run err ${args[0]} ${e && e.message}`, cwd);
    return "";
  }
}

/** 从 session/event 的 user/message 里取用户文本（排掉自动注入 / system-reminder）。 */
export function userTextOf(ev) {
  try {
    const dd = (ev && ev.data) || {};
    const sk = dd.source && dd.source.kind;
    if (sk && sk !== "user") return "";
    let t = "";
    const content = dd.content || [];
    if (typeof content === "string") t = content;
    else for (const p of content) if (p && typeof p.text === "string") t += p.text + " ";
    t = t.trim();
    if (!t) return "";
    if (t.startsWith("【qMemory") || t.startsWith("<system-reminder")) return "";
    return t;
  } catch (e) {
    return "";
  }
}

function cleanQ(t) {
  return String(t || "").replace(/<system-reminder[\s\S]*?<\/system-reminder>/g, " ").trim().slice(0, 300);
}

function getAgent(ctx, session) {
  try {
    if (ctx.agents && typeof ctx.agents.get === "function") {
      return ctx.agents.get(session && session.id);
    }
  } catch (e) {
    /* 忽略 */
  }
  return null;
}

/** 注入通道：agent.inject(msg)（延后一个 tick，避开 session append 重入守卫）。 */
export function tryInject(text, agent, cwd, onOk, sourceKind, metadata) {
  if (!CFG.inject || !text) return false;
  if (!agent || typeof agent.inject !== "function") {
    _log(`inject-skip (no api, chars=${text.length})`, cwd);
    return false;
  }
  const source = { kind: sourceKind || "user" };
  if (metadata && typeof metadata === "object" && !Array.isArray(metadata)) {
    source.metadata = metadata;
  }
  const msg = {
    id: randomUUID(),
    role: "user",
    source,
    content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\n" + text }],
  };
  setTimeout(() => {
    try {
      agent.inject(msg);
      _log(`inject ok chars=${text.length}`, cwd);
      if (typeof onOk === "function") {
        try { onOk(); } catch (e) { /* 忽略回调错误 */ }
      }
    } catch (e) {
      _log(`inject err ${e && e.message}`, cwd);
    }
  }, 0);
  return true;
}

/** Parse `gate/brief --json` payload; tolerate old plain-text output. */
function _payloadOf(raw, form) {
  const s = String(raw || "").trim();
  if (!s) return null;
  try {
    const j = JSON.parse(s);
    if (j && j.ok && j.data && typeof j.data.text === "string") return j.data;
    if (j && typeof j.text === "string") return j;
  } catch (e) {
    /* 旧版本输出 */
  }
  return { text: s, metadata: { form, version, refs: [], due: 0, impacts: 0 } };
}

function _withBarChoice(meta) {
  return Object.assign({}, meta || {}, { showTurnBar: CFG.showTurnBar });
}

/** Register the human-facing /qmemory slash command. */
export function registerQmemoryCommand(ctx, getConfig) {
  if (!ctx.commands || typeof ctx.commands.register !== "function") return false;
  const definition = {
    name: "qmemory",
    description: "View qMemory review queue or report, or generate the full ledger page.",
    input: { hint: "queue | report [--key K] | ledger", attachments: false },
    async handler(invocation) {
      const session = invocation && invocation.agent && invocation.agent.session;
      const cwd = (session && session.header && session.header.cwd) || "";
      if (!cwd) return { kind: "error", text: "当前会话没有 cwd，无法按项目定位 qMemory。" };
      const raw = String((invocation && invocation.rawInput) || "").trim();
      const parts = raw ? raw.split(/\s+/) : [];
      const sub = parts[0] || "queue";
      let args;
      if (sub === "queue") args = ["review-queue"];
      else if (sub === "report") args = ["report", "--format", "md", ...parts.slice(1)];
      else if (sub === "ledger") args = ["ledger", "-o", "ledger/index.html"];
      else return { kind: "error", text: "用法：/qmemory [queue | report [--key K] | ledger]" };
      const config = typeof getConfig === "function" ? getConfig() : {};
      const result = await runQmemory({
        python: config.python || "python",
        args,
        cwd,
        timeoutMs: Number(config.timeoutMs) > 0 ? Number(config.timeoutMs) : 8000,
        signal: invocation && invocation.signal,
      });
      if (result.error === "aborted" || (result.signal && result.signal.aborted)) {
        return { kind: "error", text: "qMemory 命令已取消。" };
      }
      if (result.error || result.status !== 0) {
        const msg = String(result.error === "timeout" ? "qMemory 命令超时" :
          (result.stderr || result.stdout || result.error || "qMemory 命令失败"));
        return { kind: "error", text: msg.trim().slice(0, 1000) };
      }
      return { kind: "success", text: String(result.stdout || "").trim().slice(0, 60000) };
    },
  };
  if (typeof ctx.effect === "function") ctx.effect(() => ctx.commands.register(definition));
  else ctx.commands.register(definition);
  return true;
}

function briefSentPath(root) {
  return join(root, ".qmemory", "brief_sent.json");
}

function briefAlready(sid, root, today) {
  try {
    if (!root) return false;
    const m = JSON.parse(readFileSync(briefSentPath(root), "utf8"));
    return !!m[sid] && m[sid] === today;
  } catch (e) {
    return false;
  }
}

function markBrief(sid, root, today) {
  try {
    if (!root) return;
    let m = {};
    try {
      m = JSON.parse(readFileSync(briefSentPath(root), "utf8"));
    } catch (e) {
      m = {};
    }
    m[sid] = today;
    mkdirSync(join(root, ".qmemory"), { recursive: true });
    writeFileSync(briefSentPath(root), JSON.stringify(m), "utf8");
  } catch (e) {
    /* 忽略 */
  }
}

/** 会话首轮 brief（每会话每个本地日最多一次；注入成功后才记账，状态落项目根）。 */
export function maybeBrief(sid, agent, cwd) {
  if (!CFG.brief) return false;
  const key = sid || "default";
  const today = _localDate();
  if (_briefSent.size > 512) {
    for (const [k, d] of _briefSent) if (d !== today) _briefSent.delete(k);
  }
  if (_briefSent.get(key) === today) return false;
  const root = projectRootOf(cwd) || ROOT;
  if (briefAlready(key, root, today)) {
    _briefSent.set(key, today);
    return false;
  }
  const payload = _payloadOf(_run(["brief", "--json"], CFG.timeoutMs, cwd), "brief");
  if (!payload || !payload.text) return false;
  return tryInject(payload.text, agent, cwd, () => {
    _briefSent.set(key, today);
    markBrief(key, root, today);
  }, QMEMORY_SOURCE, _withBarChoice(payload.metadata));
}

/** 向上找项目库（.qmemory/qMemory.db）—— job tick 只在有库的项目里跑（不建空库）。 */
export function projectDbExists(cwd) {
  try {
    if (!cwd) return false;
    let d = resolve(cwd);
    for (let i = 0; i < 7 && d; i++) {
      if (existsSync(join(d, ".qmemory", "qMemory.db"))) return true;
      const up = dirname(d);
      if (up === d) break;
      d = up;
    }
  } catch (e) {
    /* 忽略 */
  }
  return false;
}

/** 0.4：会话/消息触发 job tick（没有 tick / daemon；QM-32）—— 60s 内最多一次。 */
export function maybeJobTick(cwd) {
  if (!cwd || !CFG.jobTick) return false;
  const now = Date.now();
  if (now - lastJobTickAt < CFG.jobTickMs) return false;
  if (!projectDbExists(cwd)) return false;
  lastJobTickAt = now;
  _run(["job", "tick"], CFG.timeoutMs, cwd);
  return true;
}

/** 子进程失败时在本会话注入一条一次性提示（同会话/命令/错误不重复）。 */
function _warnRunFailures(sid, agent, cwd) {
  if (!_runErrors.length) return false;
  if (_warned.size > 512) _warned.clear();
  const fresh = [];
  for (const err of _runErrors) {
    const key = `${sid || "default"}:${err.cmd}:${err.code}`;
    if (_warned.has(key)) continue;
    _warned.add(key);
    fresh.push(err);
  }
  _runErrors.length = 0;
  if (!fresh.length) return false;
  const detail = fresh.map(e => `${e.cmd}：${e.code}`).join("；");
  return tryInject(
    `qMemory 子进程运行失败（${detail}）；本轮记忆可能不完整，详见项目 .qmemory/qmemory_plugin.log。`,
    agent, cwd);
}

/** 每轮 gate：qmemory gate "<问题>" --cwd <会话 cwd> → 注入「回想 + 一条规则」。 */
export function turnGate(q, agent, cwd, sid) {
  if (!CFG.gate || !q) return false;
  const now = Date.now();
  const key = sid || cwd || "default";
  if (now - (_gateAt.get(key) || 0) < CFG.gateEveryMs) return false;
  _gateAt.set(key, now);
  if (_gateAt.size > 256) {
    const cutoff = now - Math.max(CFG.gateEveryMs, 1000) * 60;
    for (const [k, t] of _gateAt) if (t < cutoff) _gateAt.delete(k);
  }
  const args = ["gate", "--json"];
  if (CFG.gateMaxTokens > 0) args.push("--max-tokens", String(CFG.gateMaxTokens));
  if (cwd) args.push("--cwd", cwd);
  if (process.env.QMEMORY_HARNESS) args.push("--harness", process.env.QMEMORY_HARNESS);
  args.push("--", q);
  const payload = _payloadOf(_run(args, CFG.timeoutMs, cwd), "gate");
  if (!payload || !payload.text) return false;
  return tryInject(payload.text, agent, cwd, undefined, QMEMORY_SOURCE,
    _withBarChoice(payload.metadata));
}

function _rootOf(root) {
  if (typeof root !== "string") return "";
  const r = root.trim();
  // 旧安装器会把 root 写成项目绝对路径；但经 Plugin Manager 以 link 安装时保留 '.'，
  // 那只是 profile 进程 cwd —— 不再拿它当项目根（运行期按 session cwd 路由）。
  if (!r || r === "." || r === "./") return "";
  return r;
}

function _positive(v, fallback) {
  return typeof v === "number" && Number.isFinite(v) && v > 0 ? v : fallback;
}

/** cordis 插件入口。 */
export function apply(ctx, config) {
  const c = config || {};
  ROOT = _rootOf(c.root);
  PY = (typeof c.python === "string" && c.python.trim()) ? c.python : "python";
  CFG.enabled = c.enabled !== false;
  CFG.gate = c.gate !== false;
  CFG.brief = c.brief !== false;
  CFG.inject = c.inject !== false;
  CFG.jobTick = c.jobTick !== false;
  CFG.gateEveryMs = _positive(c.gateEveryMs, GATE_EVERY_MS);
  CFG.jobTickMs = _positive(c.jobTickMs, JOB_TICK_MS);
  CFG.timeoutMs = _positive(c.timeoutMs, TIMEOUT_MS);
  CFG.showTurnBar = c.showTurnBar === "always" || c.showTurnBar === "off"
    ? c.showTurnBar : "actionable";
  CFG.writePolicy = c.writePolicy === "direct" ? "direct" : "ask";
  CFG.gateMaxTokens = (typeof c.gateMaxTokens === "number" && Number.isFinite(c.gateMaxTokens)
    && c.gateMaxTokens > 0) ? Math.floor(c.gateMaxTokens) : 0;
  if (ROOT) {
    try {
      mkdirSync(join(ROOT, ".qmemory"), { recursive: true });
      LOG = join(ROOT, ".qmemory", "qmemory_plugin.log");
      _log(`plugin-loaded v${version}`);
    } catch (e) {
      /* 忽略 */
    }
  }
  ctx.on("session/event", (session, event) => {
    try {
      if (!CFG.enabled) return;
      if (!event || event.type !== "user/message") return;
      if (!sessionEnabled(session)) return;
      const q = cleanQ(userTextOf(event));
      if (!q) return;
      const agent = getAgent(ctx, session);
      const sid = (session && (session.id || session.sessionId || session.key)) || "";
      const cwd = (session && session.header && session.header.cwd) || "";
      _runErrors.length = 0;
      maybeBrief(sid, agent, cwd);
      turnGate(q, agent, cwd, sid);
      maybeJobTick(cwd);
      _warnRunFailures(sid, agent, cwd);
    } catch (e) {
      _log(`event err ${e && e.message}`, (session && session.header && session.header.cwd) || "");
    }
  });
  if (CFG.enabled) {
    try {
      registerQmemoryApproval(ctx, () => ({ writePolicy: CFG.writePolicy }));
      const n = registerQmemoryTools(ctx, () => ({ python: PY, timeoutMs: CFG.timeoutMs }));
      registerQmemoryCommand(ctx, () => ({ python: PY, timeoutMs: CFG.timeoutMs }));
      _log(`tools registered=${n} writePolicy=${CFG.writePolicy}`);
    } catch (e) {
      _log(`tools register err ${e && e.message}`);
    }
  }
  _log("hooks bound (session/event + tools)");
}

export default { name, version, inject, apply, Config };
