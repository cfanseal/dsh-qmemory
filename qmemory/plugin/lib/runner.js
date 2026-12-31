// 异步运行 qmemory CLI（0.6 工具与审批用）。不经过 shell，不阻塞 Host 事件循环。
import { spawn } from "node:child_process";

const MAX_OUTPUT = 4 * 1024 * 1024;

/**
 * Run `python -X utf8 -m qmemory ...args`.
 * Resolves { status, stdout, stderr, error } and never rejects for a normal
 * child failure. The caller owns approval and policy.
 */
export function runQmemory({ python = "python", args = [], cwd = "", timeoutMs = 8000, signal, env } = {}) {
  return new Promise((resolve) => {
    let child;
    let settled = false;
    let timer = null;
    let stdout = "";
    let stderr = "";
    let timedOut = false;
    const finish = (result) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      resolve(result);
    };
    try {
      child = spawn(python, ["-X", "utf8", "-m", "qmemory", ...args], {
        cwd: cwd || undefined,
        env: env || process.env,
        windowsHide: true,
        signal,
      });
    } catch (error) {
      finish({ status: null, stdout: "", stderr: "", error: error && (error.code || "spawn") });
      return;
    }
    const onAbort = () => {
      try { child.kill(); } catch (e) { /* 忽略 */ }
      finish({ status: null, stdout, stderr, error: "aborted" });
    };
    if (signal) {
      if (signal.aborted) { onAbort(); return; }
      signal.addEventListener("abort", onAbort, { once: true });
    }
    if (timeoutMs > 0) {
      timer = setTimeout(() => {
        timedOut = true;
        try { child.kill(); } catch (e) { /* 忽略 */ }
      }, timeoutMs);
      if (timer.unref) timer.unref();
    }
    child.stdout.on("data", (chunk) => {
      if (stdout.length < MAX_OUTPUT) stdout += chunk.toString("utf8");
    });
    child.stderr.on("data", (chunk) => {
      if (stderr.length < MAX_OUTPUT) stderr += chunk.toString("utf8");
    });
    child.on("error", (error) => {
      finish({ status: null, stdout, stderr, error: (error && (error.code || error.message)) || "spawn" });
    });
    child.on("close", (code, sig) => {
      finish({
        status: code,
        stdout,
        stderr,
        error: timedOut ? "timeout" : (signal && signal.aborted ? "aborted" : (code === null ? sig || "spawn" : null)),
      });
    });
  });
}

/** Parse a stable `{ok,data,error}` CLI envelope; raw JSON is wrapped as data. */
export function parseEnvelope(stdout) {
  const text = String(stdout || "").trim();
  if (!text) return { ok: false, data: null, error: { code: "empty_output", message: "qmemory 没有输出" } };
  try {
    const parsed = JSON.parse(text);
    if (parsed && typeof parsed === "object" && "ok" in parsed) return parsed;
    return { ok: true, data: parsed, error: null };
  } catch (error) {
    return {
      ok: false,
      data: null,
      error: { code: "invalid_json", message: "qmemory 输出不是合法 JSON" },
    };
  }
}
