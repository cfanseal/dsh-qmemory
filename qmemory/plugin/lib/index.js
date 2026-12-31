// dsh-plugin-qMemory —— dsh-qMemory 的 DSH 薄壳插件（无第三方依赖）
//
// 1) session/event 的 user/message：
//      → 跑 `python -m qmemory gate "<本轮问题>"`（cwd = 项目根）
//      → 把返回的「回想 + 一条规则」用 agent.inject 注入（自动消息，非用户提问）
// 2) 每个会话首轮：跑 `python -m qmemory brief` 一次（幂等；落 .qmemory/brief_sent.json）
// 3) 会话开关：该会话 cwd 向上最近的 AGENTS.md 里有 `<!-- qMemory:on -->` 才启用
//    （qMemory 独立开关标记，项目侧只需要这一行，可用 QMEMORY_MARK 环境变量覆盖）
//    —— cwd 拿不到 / 异常 → fail-closed（不注入；QM-12）
//    —— gate 用 session cwd 作为子进程 cwd（按项目路由；QM-19）
//    —— QMEMORY_HARNESS 透传（harness 域；QM-34）
//
// 日志：<项目根>/.qmemory/qmemory_plugin.log
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync, appendFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { randomUUID } from "node:crypto";

export const name = "dsh-plugin-qMemory";
export const version = "0.5.0";
export const inject = ["agents"];

export const QMEMORY_MARK = process.env.QMEMORY_MARK || "<!-- qMemory:on -->";
const GATE_EVERY_MS = 1500;

let ROOT = "";
let PY = "python";
let LOG = "";
let HOOKS_BOUND = false;
let lastGateAt = 0;
const CFG = { gate: true, brief: true, inject: true, jobTick: true };
const _enCache = new Map();
const _briefSent = new Set();
const JOB_TICK_MS = 60000;
let lastJobTickAt = 0;

function _log(s) {
  try {
    if (LOG) appendFileSync(LOG, `${new Date().toISOString()} ${s}\n`, "utf8");
  } catch (e) {
    /* 忽略 */
  }
}

const EN_CACHE_MS = 5000;   // QM-29：缓存 60s → 5s（刚 init / 刚撤开关的项目别等太久）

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
      timeout: timeoutMs || 8000,
      windowsHide: true,
    });
    if (!r || r.error) {
      _log(`run err ${args[0]} ${(r && r.error && r.error.code) || ""}`);
      return "";
    }
    return (r.stdout || "").trim();
  } catch (e) {
    _log(`run err ${args[0]} ${e && e.message}`);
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
export function tryInject(text, agent) {
  if (!CFG.inject || !text) return false;
  if (!agent || typeof agent.inject !== "function") {
    _log(`inject-skip (no api, chars=${text.length})`);
    return false;
  }
  const msg = {
    id: randomUUID(),
    role: "user",
    source: { kind: "user" },
    content: [{ type: "text", text: "【qMemory 注入（自动·非用户提问）】\n" + text }],
  };
  setTimeout(() => {
    try {
      agent.inject(msg);
      _log(`inject ok chars=${text.length}`);
    } catch (e) {
      _log(`inject err ${e && e.message}`);
    }
  }, 0);
  return true;
}

function briefSentPath() {
  return join(ROOT, ".qmemory", "brief_sent.json");
}

function briefAlready(sid) {
  try {
    const m = JSON.parse(readFileSync(briefSentPath(), "utf8"));
    const today = new Date().toISOString().slice(0, 10);
    return !!m[sid] && m[sid] === today;
  } catch (e) {
    return false;
  }
}

function markBrief(sid) {
  try {
    let m = {};
    try {
      m = JSON.parse(readFileSync(briefSentPath(), "utf8"));
    } catch (e) {
      m = {};
    }
    m[sid] = new Date().toISOString().slice(0, 10);
    writeFileSync(briefSentPath(), JSON.stringify(m), "utf8");
  } catch (e) {
    /* 忽略 */
  }
}

/** 会话首轮 brief（每会话每天一次）。 */
export function maybeBrief(sid, agent, cwd) {
  if (!CFG.brief) return false;
  const key = sid || "default";
  if (_briefSent.has(key) || briefAlready(key)) return false;
  _briefSent.add(key);
  const txt = _run(["brief"], 8000, cwd);
  if (!txt) return false;
  markBrief(key);
  return tryInject(txt, agent);
}

/** 向上找项目库（.qmemory/qMemory.db）—— job tick 只在有库的项目里跑（不建空库）。 */
export function projectDbExists(cwd) {
  try {
    if (!cwd) return false;
    let d = cwd;
    for (let i = 0; i < 6 && d; i++) {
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
  if (now - lastJobTickAt < JOB_TICK_MS) return false;
  if (!projectDbExists(cwd)) return false;
  lastJobTickAt = now;
  _run(["job", "tick"], 8000, cwd);
  return true;
}

/** 每轮 gate：qmemory gate "<问题>" --cwd <会话 cwd> → 注入「回想 + 一条规则」。 */
export function turnGate(q, agent, cwd) {
  if (!CFG.gate || !q) return false;
  const now = Date.now();
  if (now - lastGateAt < GATE_EVERY_MS) return false;
  lastGateAt = now;
  const args = ["gate", q];
  if (cwd) args.push("--cwd", cwd);
  if (process.env.QMEMORY_HARNESS) args.push("--harness", process.env.QMEMORY_HARNESS);
  const txt = _run(args, 8000, cwd);
  if (!txt) return false;
  return tryInject(txt, agent);
}

/** cordis 插件入口。 */
export function apply(ctx, config) {
  ROOT = (config && config.root) || "";
  PY = (config && String(config.python || "").includes("python")) ? config.python : "python";
  CFG.gate = !(config && config.gate === false);
  CFG.brief = !(config && config.brief === false);
  CFG.inject = !(config && config.inject === false);
  CFG.jobTick = !(config && config.jobTick === false);
  if (ROOT) {
    try {
      mkdirSync(join(ROOT, ".qmemory"), { recursive: true });
      LOG = join(ROOT, ".qmemory", "qmemory_plugin.log");
      _log(`plugin-loaded v${version}`);
    } catch (e) {
      /* 忽略 */
    }
  }
  if (HOOKS_BOUND) return;
  HOOKS_BOUND = true;
  ctx.on("session/event", (session, event) => {
    try {
      if (!event || event.type !== "user/message") return;
      if (!sessionEnabled(session)) return;
      const q = cleanQ(userTextOf(event));
      if (!q) return;
      const agent = getAgent(ctx, session);
      const sid = (session && (session.id || session.sessionId || session.key)) || "";
      const cwd = (session && session.header && session.header.cwd) || "";
      maybeBrief(sid, agent, cwd);
      turnGate(q, agent, cwd);
      maybeJobTick(cwd);
    } catch (e) {
      _log(`event err ${e && e.message}`);
    }
  });
  _log("hooks bound (session/event: user/message → gate + brief)");
}

export default { name, version, inject, apply };
