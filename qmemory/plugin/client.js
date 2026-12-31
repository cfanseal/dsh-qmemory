// qMemory 的 Client 半壳：只做一件事 —— 把 qMemory 自动注入的用户气泡从聊天视图隐藏。
// 注入消息仍然在会话日志与模型历史里（回放/fork 不受影响），这里只是 exclusive 认领
// user/message 事件，让 Chat 不再为它生成节点。新版 Host 用 source.kind=qmemory
// 避免它进入待处理 steering 列表；旧日志里 source.kind=user 的带前缀消息也兼容隐藏。
window.__ModuleLoader__.load({
  id: "dsh-plugin-qMemory",
  factory() {
    const PREFIX = "【qMemory 注入（自动·非用户提问）】";
    const FAILURE = "qMemory 子进程运行失败";
    const MEMORY_SOURCE = "qmemory";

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

    function locationOf(context) {
      return (context.start && context.start.location) ||
        (context.matches && context.matches[0] && context.matches[0].location) ||
        { kind: "unresolved" };
    }

    function HiddenInjection() {
      return null;
    }

    const definition = {
      kind: "qmemory-hidden-injection",
      target: "chat",
      match(event) {
        if (!isRoutineInjection(event)) return null;
        // exclusive：Chat target 上的其他 Definition（含内置 input-message）不再为它建节点。
        return { id: String(event.data.id), role: "start", exclusive: true };
      },
      start: () => ({ hidden: true }),
      update: (context) => context.state,
      buildViewNode(context) {
        const anchor = (context.start && context.start.event && context.start.event.seq) ||
          (context.matches && context.matches[0] && context.matches[0].event && context.matches[0].event.seq) || 0;
        return {
          key: context.key,
          kind: "qmemory-hidden-injection",
          id: context.id,
          target: "chat",
          anchorSeq: anchor,
          location: locationOf(context),
          visibility: "hidden",
          data: {},
        };
      },
    };

    return {
      inject: ["uiConversation", "slots"],
      apply(ctx) {
        ctx.uiConversation.events.register(definition);
        ctx.slots.inject("conversation.chat.node", () => ctx.slots.register({
          name: "conversation.chat.node",
          key: "qmemory-hidden-injection",
        }, HiddenInjection));
      },
    };
  },
});
