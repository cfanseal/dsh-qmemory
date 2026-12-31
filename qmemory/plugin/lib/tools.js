// qMemory DSH tools（0.6 判断台账）。工具只做两件事：
// 1) 用异步子进程跑 `python -m qmemory ... --json`；
// 2) 在 Host 侧对写工具强制 DSH tools/pre-execute ask（默认），不依赖系统提示。
import { runQmemory, parseEnvelope } from "./runner.js";

export const WRITE_TOOLS = new Set([
  "qmemory_add", "qmemory_review", "qmemory_revise",
  "qmemory_archive", "qmemory_restore", "qmemory_delete",
]);
export const TOOL_NAMES = [
  "qmemory_search", "qmemory_get", "qmemory_review_queue", "qmemory_add",
  "qmemory_review", "qmemory_revise", "qmemory_use", "qmemory_audit", "qmemory_report",
  "qmemory_calibration", "qmemory_archive", "qmemory_restore", "qmemory_delete",
];

const DECISIONS = ["supported", "falsified", "inconclusive", "void", "deferred", "reopen"];

function schema(properties, required = []) {
  return { type: "object", properties, required, additionalProperties: false };
}

function def(name, description, parameters) {
  return {
    name,
    description,
    parameters,
    output: {
      schema: { type: "object", additionalProperties: true },
      render: (_args, value) => [{ type: "text", text: JSON.stringify(value, null, 2) }],
    },
  };
}

/** Pure command builder so JS tests can verify shell-free argument shaping. */
export function buildArgs(name, args) {
  const a = args || {};
  switch (name) {
    case "qmemory_search": {
      const out = ["search", String(a.query ?? ""), "-k", String(a.k ?? 6), "--json"];
      if (a.scopes) out.push("--scopes", String(a.scopes));
      return out;
    }
    case "qmemory_get":
      return ["get", String(a.key ?? ""), "--json", "--full"];
    case "qmemory_review_queue": {
      const out = ["review-queue", "--json"];
      if (a.today) out.push("--today", String(a.today));
      return out;
    }
    case "qmemory_add": {
      const out = ["add", String(a.claim ?? ""), "--as-of", String(a.as_of ?? ""),
        "--falsified-by", String(a.falsified_by ?? ""), "--json"];
      if (a.kind) out.push("--kind", String(a.kind));
      if (a.trigger) out.push("--trigger", String(a.trigger));
      if (a.body) out.push("--body", String(a.body));
      if (a.confidence !== undefined && a.confidence !== null) out.push("--confidence", String(a.confidence));
      return out;
    }
    case "qmemory_review": {
      const out = ["review", String(a.key ?? ""), "--decision", String(a.decision ?? ""),
        "--evidence", String(a.evidence ?? ""), "--requested-by", "model", "--json"];
      if (a.assert_id !== undefined && a.assert_id !== null) out.push("--assert", String(a.assert_id));
      if (a.due_after) out.push("--due-after", String(a.due_after));
      if (a.note) out.push("--note", String(a.note));
      if (a.confidence_after !== undefined && a.confidence_after !== null) {
        out.push("--confidence-after", String(a.confidence_after));
      }
      if (a.request_id) out.push("--request-id", String(a.request_id));
      return out;
    }
    case "qmemory_revise": {
      const out = ["revise", String(a.key ?? ""), "--new-claim", String(a.new_claim ?? ""),
        "--as-of", String(a.as_of ?? ""), "--falsified-by", String(a.falsified_by ?? ""), "--json"];
      if (a.note) out.push("--note", String(a.note));
      if (a.new_proposition === true) out.push("--new-proposition");
      if (a.confidence !== undefined && a.confidence !== null) out.push("--confidence", String(a.confidence));
      return out;
    }
    case "qmemory_use": {
      const out = ["use", String(a.key ?? ""), "--outcome", String(a.outcome ?? "accepted"), "--json"];
      if (typeof a.right === "boolean") out.push("--right", a.right ? "true" : "false");
      if (a.purpose) out.push("--purpose", String(a.purpose));
      return out;
    }
    case "qmemory_audit":
      return ["audit", "--json"];
    case "qmemory_report": {
      const fmt = a.format === "md" ? "md" : "json";
      const out = ["report", "--format", fmt];
      if (a.key) out.push("--key", String(a.key));
      if (a.since) out.push("--since", String(a.since));
      if (a.until) out.push("--until", String(a.until));
      if (a.as_of) out.push("--as-of", String(a.as_of));
      if (a.redact === true) out.push("--redact");
      return out;
    }
    case "qmemory_calibration":
      return ["calibration", "--json"];
    case "qmemory_archive": {
      const out = ["archive", String(a.key ?? ""), "--json"];
      if (a.reason) out.push("--reason", String(a.reason));
      return out;
    }
    case "qmemory_restore":
      return ["restore", String(a.key ?? ""), "--json"];
    case "qmemory_delete": {
      const out = ["delete", String(a.key ?? ""), "--json"];
      if (a.reason) out.push("--reason", String(a.reason));
      return out;
    }
    default:
      throw new Error(`unknown qmemory tool: ${name}`);
  }
}

export function cwdOf(exec) {
  const session = exec && exec.agent && exec.agent.session;
  return (session && session.header && session.header.cwd) ||
    (session && session.cwd) || (exec && exec.cwd) || "";
}

function error(code, message) {
  return { ok: false, data: null, error: { code, message: String(message || code) } };
}

function failureFromProcess(result, name, stderr) {
  const env = parseEnvelope(result.stdout);
  if (env && env.ok === false && env.error && env.error.code) return env;
  let code = "failed";
  if (result.error === "timeout") code = "timeout";
  else if (result.error === "aborted") code = "aborted";
  else if (result.error) code = result.error;
  else if (result.status === 1 && name === "qmemory_get") code = "not_found";
  else if (result.status !== null && result.status !== 0) code = `exit_${result.status}`;
  const message = String(stderr || result.stdout || result.error || "qmemory 子进程失败").trim().slice(0, 500);
  return error(code, message);
}

export async function runTool(name, args, exec, opts = {}) {
  const cwd = cwdOf(exec);
  if (!cwd) return error("no_cwd", "当前会话没有 cwd，qMemory 无法按项目路由");
  const config = opts.config || {};
  const python = config.python || "python";
  const timeoutMs = Number(config.timeoutMs) > 0 ? Number(config.timeoutMs) : 8000;
  let argv;
  try {
    argv = buildArgs(name, args);
  } catch (e) {
    return error("bad_tool", e.message);
  }
  const result = await runQmemory({
    python, args: argv, cwd, timeoutMs, signal: exec && exec.signal,
  });
  if (result.status === 0 && !result.error) {
    if (name === "qmemory_report" && (args && args.format === "md")) {
      return { ok: true, data: { format: "md", markdown: result.stdout.trim() }, error: null };
    }
    return parseEnvelope(result.stdout);
  }
  return failureFromProcess(result, name, result.stderr);
}

function toolDefs(getConfig) {
  return [
    def("qmemory_search",
      "Search project memory for judgments, evidence and related notes. Read-only; does not raise hits.",
      schema({
        query: { type: "string", description: "Natural-language query." },
        k: { type: "integer", minimum: 1, maximum: 20, description: "Maximum results; default 6." },
        scopes: { type: "string", description: "Optional comma-separated domains: project,shared,profile,harness,all." },
      }, ["query"])),
    def("qmemory_get",
      "Get one judgment with its edges, assertions, recent reviews and impacts.",
      schema({ key: { type: "string", description: "Judgment key." } }, ["key"])),
    def("qmemory_review_queue",
      "List open impacts, due assertions, stale nodes and orphaned assertions.",
      schema({ today: { type: "string", description: "YYYY-MM-DD; defaults to today." } })),
    def("qmemory_add",
      "Add a judgment. as_of and falsified_by are required. Requires DSH approval.",
      schema({
        claim: { type: "string", description: "The judgment." },
        kind: { type: "string", description: "judgment, fact, entity, opinion or question." },
        as_of: { type: "string", description: "Knowledge freshness date YYYY-MM-DD." },
        falsified_by: { type: "string", description: "What evidence would falsify this judgment." },
        trigger: { type: "string", description: "Optional recall trigger words." },
        body: { type: "string", description: "Optional supporting body." },
        confidence: { type: "number", minimum: 0, maximum: 1, description: "Optional subjective confidence." },
      }, ["claim", "as_of", "falsified_by"])),
    def("qmemory_review",
      "Record a review. This is the only normal way to change a verdict. Requires DSH approval.",
      schema({
        key: { type: "string", description: "Judgment key." },
        decision: { type: "string", enum: DECISIONS, description: "supported, falsified, inconclusive, void, deferred or reopen." },
        evidence: { type: "string", description: "Required for supported/falsified/reopen; for inconclusive evidence or note." },
        assert_id: { type: "integer", description: "Optional assertion id; must belong to the same key." },
        due_after: { type: "string", description: "Next review date YYYY-MM-DD; never rewrites asserts.due." },
        note: { type: "string", description: "Required for reopen; otherwise optional." },
        confidence_after: { type: "number", minimum: 0, maximum: 1 },
        request_id: { type: "string", description: "Optional idempotency key." },
      }, ["key", "decision"])),
    def("qmemory_revise",
      "Revise a judgment into a new version. Pending assertions migrate unless new_proposition is true. Requires DSH approval.",
      schema({
        key: { type: "string" }, new_claim: { type: "string" },
        as_of: { type: "string" }, falsified_by: { type: "string" },
        note: { type: "string" },
        new_proposition: { type: "boolean", description: "True voids pending assertions instead of migrating them." },
        confidence: { type: "number", minimum: 0, maximum: 1 },
      }, ["key", "new_claim", "as_of", "falsified_by"])),
    def("qmemory_use",
      "Record that a judgment was used or rejected (feedback only; never changes its verdict).",
      schema({
        key: { type: "string" },
        outcome: { type: "string", enum: ["accepted", "rejected"] },
        right: { type: "boolean", description: "Optional correctness of this use." },
        purpose: { type: "string" },
      }, ["key", "outcome"])),
    def("qmemory_audit",
      "Run the audit rules and list current findings plus open impact count.",
      schema({})),
    def("qmemory_report",
      "Produce a judgment-ledger audit report, optionally scoped by key, activity window, as-of date and redaction.",
      schema({
        key: { type: "string" }, since: { type: "string" }, until: { type: "string" },
        as_of: { type: "string" },
        format: { type: "string", enum: ["md", "json"], description: "Default json." },
        redact: { type: "boolean", description: "Replace review evidence with [REDACTED]." },
      })),
    def("qmemory_calibration",
      "Get confidence calibration (Brier/ECE) over reviews with confidence_after.",
      schema({})),
    def("qmemory_archive",
      "Archive one judgment (retired; pending assertions become void). Requires DSH approval.",
      schema({
        key: { type: "string" },
        reason: { type: "string", description: "Optional archive reason." },
      }, ["key"])),
    def("qmemory_restore",
      "Restore an archived judgment to active. Requires DSH approval.",
      schema({ key: { type: "string" } }, ["key"])),
    def("qmemory_delete",
      "Soft-delete one judgment with a traceable archive reason. Requires DSH approval.",
      schema({
        key: { type: "string" },
        reason: { type: "string" },
      }, ["key"])),
  ];
}

/**
 * Register all nine tools. `ctx.effect` owns each registration's disposer.
 * `getConfig` returns the live {python, timeoutMs} subset of the plugin config.
 */
export function registerQmemoryTools(ctx, getConfig) {
  if (!ctx.tools || typeof ctx.tools.register !== "function") return 0;
  const config = typeof getConfig === "function" ? getConfig : () => ({});
  let n = 0;
  for (const toolName of TOOL_NAMES) {
    const definition = toolDefs(config).find(t => t.name === toolName);
    definition.execute = (args, exec) => runTool(toolName, args, exec, { config: config() });
    const install = () => ctx.tools.register(definition);
    if (typeof ctx.effect === "function") ctx.effect(install);
    else install();
    n += 1;
  }
  return n;
}

/** Host-side write approval. This listener is the authoritative policy boundary. */
export function registerQmemoryApproval(ctx, getConfig) {
  if (!ctx || typeof ctx.on !== "function") return false;
  ctx.on("tools/pre-execute", async (exec, next) => {
    if (!exec || !WRITE_TOOLS.has(exec.name)) return next();
    const config = typeof getConfig === "function" ? getConfig() : {};
    const policy = config.writePolicy === "direct" ? "direct" : "ask";
    if (policy === "direct") return next();
    return {
      kind: "ask",
      reason: `qMemory write tool ${exec.name} may modify the project judgment ledger.`,
      displayReason: {
        en: `qMemory wants to modify the project judgment ledger (${exec.name}).`,
        zh: `qMemory 要修改项目判断台账（${exec.name}）。`,
      },
    };
  });
  return true;
}
