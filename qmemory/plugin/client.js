// qMemory 的 Client 半壳（0.6）：
// 1) exclusive 认领 qMemory 自动注入，聊天里不生成原始用户气泡；
// 2) 读取注入 source.metadata（refs/due/impacts/version/form/showTurnBar），
//    showTurnBar=actionable（默认）且 due/impacts 非空时，改渲染紧凑记忆条；
// 3) 注入消息仍留在会话日志与模型历史里，回放/fork 不受影响。
window.__ModuleLoader__.load({
  id: "dsh-plugin-qMemory",
  factory(require) {
    const PREFIX = "【qMemory 注入（自动·非用户提问）】";
    const FAILURE = "qMemory 子进程运行失败";
    const MEMORY_SOURCE = "qmemory";
    let React = null;
    try {
      if (typeof require === "function") React = require("react");
    } catch (e) {
      React = null;
    }

    function textOf(event) {
      try {
        const content = event && event.data && event.data.content;
        if (typeof content === "string") return content;
        if (!Array.isArray(content)) return "";
        let text = "";
        for (const block of content) {
          if (block && block.type === "text" && typeof block.text === "string") text += block.text;
        }
        return text;
      } catch (e) {
        return "";
      }
    }

    function isRoutineInjection(event) {
      if (!event || event.type !== "user/message") return false;
      const data = event.data || {};
      const kind = data.source && data.source.kind;
      if (kind !== MEMORY_SOURCE && kind !== "user") return false;
      const text = textOf(event);
      // 子进程失败提示是给用户看的诊断，不隐藏；正常回想/brief 注入才隐藏。
      return text.startsWith(PREFIX) && !text.includes(FAILURE);
    }

    function metadataOf(event) {
      try {
        const m = event && event.data && event.data.source && event.data.source.metadata;
        return m && typeof m === "object" && !Array.isArray(m) ? m : null;
      } catch (e) {
        return null;
      }
    }

    function barMode(meta) {
      const mode = meta && typeof meta.showTurnBar === "string" ? meta.showTurnBar : "actionable";
      return mode === "always" || mode === "off" ? mode : "actionable";
    }

    function actionable(meta) {
      if (!meta) return false;
      const mode = barMode(meta);
      if (mode === "off") return false;
      if (mode === "always") return true;
      return Number(meta.due || 0) > 0 || Number(meta.impacts || 0) > 0;
    }

    function locationOf(context) {
      return (context.start && context.start.location) ||
        (context.matches && context.matches[0] && context.matches[0].location) ||
        { kind: "unresolved" };
    }

    function eventOf(context) {
      return (context.start && context.start.event) ||
        (context.matches && context.matches[0] && context.matches[0].event) ||
        null;
    }

    function HiddenInjection() {
      return null;
    }

    function MemoryBar({ node }) {
      if (!React || !node) return null;
      const meta = (node.data && node.data.metadata) || {};
      const refs = Array.isArray(meta.refs) ? meta.refs.slice(0, 3) : [];
      const parts = ["qMemory"];
      if (meta.form) parts.push(String(meta.form));
      if (Number(meta.due || 0) > 0) parts.push("到期 " + Number(meta.due));
      if (Number(meta.impacts || 0) > 0) parts.push("影响 " + Number(meta.impacts));
      if (refs.length) parts.push("引用 " + refs.join("、"));
      return React.createElement("div", {
        role: "status",
        "data-qmemory-bar": String(meta.form || "memory"),
        title: meta.version ? ("qMemory " + meta.version) : "qMemory",
        style: {
          margin: "4px auto",
          padding: "4px 10px",
          border: "1px solid rgba(127,127,127,0.35)",
          borderRadius: 999,
          fontSize: 12,
          lineHeight: 1.5,
          opacity: 0.82,
          maxWidth: "100%",
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
        },
      }, parts.join(" · "));
    }

    const definition = {
      kind: "qmemory-hidden-injection",
      target: "chat",
      match(event) {
        if (!isRoutineInjection(event)) return null;
        // exclusive：Chat target 上的其他 Definition（含内置 input-message）不再为它建节点。
        return { id: String(event.data.id), role: "start", exclusive: true };
      },
      start: () => ({}),
      update: (context) => context.state,
      buildViewNode(context) {
        const event = eventOf(context);
        const meta = metadataOf(event);
        const anchor = (event && event.seq) ||
          (context.matches && context.matches[0] && context.matches[0].event && context.matches[0].event.seq) || 0;
        const common = {
          key: context.key,
          id: context.id,
          target: "chat",
          anchorSeq: anchor,
          location: locationOf(context),
        };
        if (actionable(meta)) {
          return {
            ...common,
            kind: "qmemory-memory-bar",
            visibility: "visible",
            data: { metadata: meta },
          };
        }
        return {
          ...common,
          kind: "qmemory-hidden-injection",
          visibility: "hidden",
          data: {},
        };
      },
    };

    return {
      inject: ["uiConversation", "slots"],
      apply(ctx) {
        ctx.uiConversation.events.register(definition);
        ctx.slots.inject("conversation.chat.node", () => {
          ctx.slots.register({
            name: "conversation.chat.node",
            key: "qmemory-hidden-injection",
          }, HiddenInjection);
          ctx.slots.register({
            name: "conversation.chat.node",
            key: "qmemory-memory-bar",
          }, MemoryBar);
        });
      },
      // 供测试使用（不进入 DSH 运行时契约）。
      _test: { metadataOf, barMode, actionable, MemoryBar },
    };
  },
});
