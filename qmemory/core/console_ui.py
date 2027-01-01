# -*- coding: utf-8 -*-
"""qMemory 本地管理台模板（0.11）：深色星云主题，DB 直读，不依赖 Markdown。

模板只含 `__TOKEN__` / `__READONLY__` 两个占位符，由 admin.py 注入。
"""
from __future__ import annotations

HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>qMemory 管理台 · 记忆星云</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23070b18'/%3E%3Cpath d='M8 21L15 9l9 7' fill='none' stroke='%238b7cff' stroke-width='2' stroke-linecap='round'/%3E%3Ccircle cx='8' cy='21' r='2.6' fill='%238b7cff'/%3E%3Ccircle cx='15' cy='9' r='3' fill='%233fd0c9'/%3E%3Ccircle cx='24' cy='16' r='2.6' fill='%23f2c66d'/%3E%3C/svg%3E">
<style>
:root{
  --bg:#060713;--panel:rgba(16,19,40,.70);--panel2:rgba(23,27,58,.72);
  --line:rgba(126,144,255,.16);--line2:rgba(126,144,255,.28);
  --ink:#eef1ff;--muted:#8f98bd;--dim:#59618a;
  --cyan:#5ee7ff;--violet:#9b7bff;--pink:#ff5fa2;--amber:#ffcf6e;
  --green:#6ef2b0;--red:#ff6b81;--brand:#8a7dff;
  --shadow:0 22px 70px rgba(0,0,0,.45);
  --font:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;font-family:var(--font);color:var(--ink);background:var(--bg);overflow:hidden}
button,input,select,textarea{font-family:inherit}
button{cursor:pointer}
::selection{background:rgba(94,231,255,.28)}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:rgba(126,144,255,.25);border-radius:99px}
::-webkit-scrollbar-track{background:transparent}
.aurora{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0}
.aurora i{position:absolute;border-radius:50%;filter:blur(80px);opacity:.38;animation:drift 18s ease-in-out infinite alternate}
.aurora i:nth-child(1){width:520px;height:520px;left:-120px;top:-160px;background:radial-gradient(circle,#5b4dff,transparent 68%)}
.aurora i:nth-child(2){width:440px;height:440px;right:-120px;top:10%;background:radial-gradient(circle,#00c2ff,transparent 66%);animation-delay:-6s}
.aurora i:nth-child(3){width:500px;height:500px;left:20%;bottom:-230px;background:radial-gradient(circle,#ff4fa3,transparent 68%);animation-delay:-11s}
.aurora i:nth-child(4){width:300px;height:300px;right:18%;bottom:-80px;background:radial-gradient(circle,#7cffb2,transparent 68%);animation-delay:-3s}
@keyframes drift{to{transform:translate3d(40px,-28px,0) scale(1.08)}}
.stars{position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.55;
  background-image:
    radial-gradient(1px 1px at 12% 18%,rgba(255,255,255,.8),transparent 60%),
    radial-gradient(1px 1px at 38% 12%,rgba(160,200,255,.65),transparent 60%),
    radial-gradient(1px 1px at 74% 24%,rgba(255,255,255,.65),transparent 60%),
    radial-gradient(1.4px 1.4px at 22% 66%,rgba(190,170,255,.7),transparent 60%),
    radial-gradient(1px 1px at 66% 72%,rgba(140,235,255,.65),transparent 60%),
    radial-gradient(1px 1px at 88% 54%,rgba(255,255,255,.55),transparent 60%),
    radial-gradient(1px 1px at 48% 40%,rgba(255,210,160,.55),transparent 60%);
  background-size:420px 320px,520px 390px,610px 430px,460px 340px,540px 410px,480px 360px,380px 300px;
  animation:twinkle 8s ease-in-out infinite alternate}
@keyframes twinkle{to{opacity:.3}}
.app{position:relative;z-index:1;display:flex;height:100vh}
.side{width:244px;flex:0 0 244px;padding:20px 14px 16px;display:flex;flex-direction:column;
  background:linear-gradient(180deg,rgba(10,12,28,.86),rgba(10,12,28,.62));
  border-right:1px solid var(--line);backdrop-filter:blur(22px)}
.brand{display:flex;align-items:center;gap:10px;padding:2px 8px 18px}
.logo{width:40px;height:40px;flex:0 0 40px;display:grid;place-items:center;
  filter:drop-shadow(0 0 11px rgba(139,124,255,.50)) drop-shadow(0 0 24px rgba(63,208,201,.20))}
.logo svg{width:36px;height:36px;display:block}
.brand b{display:block;font-size:17px;letter-spacing:.3px;background:linear-gradient(90deg,#fff,#b8c7ff);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.brand span{display:block;font-size:10px;color:var(--muted);letter-spacing:.18em;margin-top:2px}
.picker{padding:10px 10px 12px;border:1px solid var(--line);border-radius:14px;
  background:linear-gradient(145deg,rgba(37,43,92,.48),rgba(18,20,42,.35));margin-bottom:14px}
.picker label{display:block;font-size:10px;color:var(--muted);letter-spacing:.12em;margin-bottom:6px}
.picker select{width:100%;background:rgba(4,6,18,.65);color:var(--ink);border:1px solid var(--line2);
  border-radius:9px;padding:8px 9px;font-size:12px;outline:none}
.space-meta{font-size:10px;color:var(--muted);line-height:1.7;margin-top:7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nav{display:flex;flex-direction:column;gap:4px;margin-top:2px}
.nav button{display:flex;align-items:center;gap:10px;width:100%;padding:10px 12px;border:1px solid transparent;
  background:transparent;color:#b9c2e6;border-radius:10px;font-size:13px;text-align:left;transition:.18s}
.nav button:hover{background:rgba(124,110,255,.10);color:#fff;border-color:rgba(124,110,255,.16)}
.nav button.on{background:linear-gradient(90deg,rgba(94,231,255,.14),rgba(155,123,255,.12));
  color:#fff;border-color:rgba(126,144,255,.28);box-shadow:inset 3px 0 0 var(--cyan)}
.side-foot{margin-top:auto;padding:18px 8px 0;border-top:1px solid var(--line)}
.live{font-size:10px;letter-spacing:.14em;color:var(--green);display:flex;align-items:center;gap:7px}
.pulse{width:7px;height:7px;border-radius:50%;background:var(--green);box-shadow:0 0 12px var(--green);animation:pulse 1.8s infinite}
@keyframes pulse{50%{opacity:.35;transform:scale(.7)}}
.muted{color:var(--muted);font-size:11px}
#sideVer{margin-top:6px}
.main{flex:1;min-width:0;display:flex;flex-direction:column}
.topbar{height:68px;flex:0 0 68px;display:flex;align-items:center;justify-content:space-between;gap:16px;
  padding:0 26px;border-bottom:1px solid var(--line);background:rgba(7,9,22,.34);backdrop-filter:blur(12px)}
.crumbs{display:flex;align-items:center;gap:12px;min-width:0}
.crumbs .space-title{font-size:15px;font-weight:650;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.badge{font-size:10px;padding:3px 8px;border-radius:99px;border:1px solid var(--line2);color:var(--muted);white-space:nowrap}
.badge.ro{color:var(--amber);border-color:rgba(255,207,110,.35);background:rgba(255,207,110,.07)}
.badge.db{color:var(--cyan);border-color:rgba(94,231,255,.3);background:rgba(94,231,255,.06)}
.top-actions{display:flex;align-items:center;gap:8px}
#globalSearch{width:min(320px,26vw);min-width:140px;background:rgba(3,5,16,.55);border:1px solid var(--line);
  color:var(--ink);border-radius:10px;padding:9px 12px;font-size:12px;outline:none;transition:.2s}
#globalSearch:focus{border-color:rgba(94,231,255,.48);box-shadow:0 0 0 3px rgba(94,231,255,.07)}
.btn{border:1px solid var(--line);background:rgba(20,23,48,.72);color:#cdd6ff;border-radius:9px;
  padding:8px 12px;font-size:12px;transition:.18s;white-space:nowrap}
.btn:hover{border-color:rgba(94,231,255,.5);color:#fff;transform:translateY(-1px)}
.btn.primary{border:0;background:linear-gradient(135deg,var(--cyan),var(--violet) 55%,var(--pink));
  color:#071021;font-weight:700;box-shadow:0 8px 28px rgba(124,110,255,.30)}
.btn.primary:hover{box-shadow:0 10px 34px rgba(94,231,255,.26)}
.btn.danger{border-color:rgba(255,107,129,.35);color:#ff9aaa}
.btn.good{border-color:rgba(110,242,176,.35);color:#8dffc5}
.btn.tiny{padding:4px 8px;font-size:10px;border-radius:7px}
.content{flex:1;min-height:0;overflow:auto;padding:26px 28px 40px}
.tab{display:none;animation:rise .28s ease}
.tab.on{display:block}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.hero{display:flex;justify-content:space-between;gap:20px;align-items:flex-end;margin-bottom:20px}
.hero h2{margin:0;font-size:24px;letter-spacing:-.02em;font-weight:750}
.hero h2 em{font-style:normal;background:linear-gradient(90deg,var(--cyan),var(--violet),var(--pink));
  -webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{margin:6px 0 0;color:var(--muted);font-size:12px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(142px,1fr));gap:12px}
.card{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:15px;padding:14px 15px;
  background:linear-gradient(145deg,rgba(31,36,78,.58),rgba(12,14,34,.48));
  box-shadow:0 12px 34px rgba(0,0,0,.20);backdrop-filter:blur(16px);transition:.2s}
.card:hover{transform:translateY(-2px);border-color:rgba(126,144,255,.32)}
.card:after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;
  background:radial-gradient(260px circle at 0 0,rgba(94,231,255,.10),transparent 50%)}
.card .num{font-size:25px;font-weight:780;letter-spacing:-.03em;line-height:1.1;background:linear-gradient(120deg,#fff,#b8c8ff);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.card .lab{font-size:10px;color:var(--muted);letter-spacing:.08em;margin-top:6px}
.card .sub{font-size:10px;color:var(--dim);margin-top:3px}
.grid2{display:grid;grid-template-columns:1.55fr 1fr;gap:16px;margin-top:16px}
.panel{border:1px solid var(--line);border-radius:16px;background:var(--panel);padding:16px;
  box-shadow:var(--shadow);backdrop-filter:blur(18px)}
.panel h3{margin:0 0 12px;font-size:13px;font-weight:650;display:flex;align-items:center;justify-content:space-between;gap:8px}
.panel h3 small{color:var(--dim);font-weight:400;font-size:10px}
.health-wrap{display:flex;align-items:center;gap:16px}
.ring{width:136px;height:136px;border-radius:50%;position:relative;display:grid;place-items:center;
  background:conic-gradient(from 210deg,var(--cyan),var(--violet) 52%,var(--pink) 74%,rgba(255,255,255,.08) 0)}
.ring:before{content:"";position:absolute;inset:9px;border-radius:50%;background:#0b0e20}
.ring b{position:relative;z-index:1;font-size:27px;letter-spacing:-.04em}
.ring span{position:relative;z-index:1;font-size:9px;color:var(--muted);letter-spacing:.12em;margin-top:-22px}
.health-copy{font-size:12px;color:var(--muted);line-height:1.8}
.health-copy strong{color:var(--ink);font-weight:650}
table{width:100%;border-collapse:collapse;font-size:12px}
th{text-align:left;font-weight:500;color:var(--muted);font-size:10px;letter-spacing:.07em;padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:9px 10px;border-bottom:1px solid rgba(126,144,255,.08);vertical-align:middle}
tr.click{cursor:pointer}tr.click:hover td{background:rgba(124,110,255,.075)}
.key{font-family:"Cascadia Code",Consolas,monospace;color:#a9b8ff;font-size:11px}
.claim{max-width:560px;color:#d8defa;line-height:1.55}
.chip{display:inline-flex;align-items:center;gap:4px;font-size:10px;padding:2px 8px;border-radius:99px;
  border:1px solid var(--line);color:#bfc8ee;background:rgba(124,110,255,.08);white-space:nowrap}
.chip.cyan{color:var(--cyan);border-color:rgba(94,231,255,.28);background:rgba(94,231,255,.07)}
.chip.pink{color:#ff9cc6;border-color:rgba(255,95,162,.3);background:rgba(255,95,162,.07)}
.chip.green{color:#8dffc5;border-color:rgba(110,242,176,.3);background:rgba(110,242,176,.06)}
.chip.amber{color:#ffd98f;border-color:rgba(255,207,110,.3);background:rgba(255,207,110,.06)}
.chip.red{color:#ff9aaa;border-color:rgba(255,107,129,.3);background:rgba(255,107,129,.06)}
.bar{height:4px;border-radius:99px;background:rgba(126,144,255,.14);overflow:hidden;min-width:46px}
.bar i{display:block;height:100%;border-radius:99px;background:linear-gradient(90deg,var(--cyan),var(--violet))}
.filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.filters input,.filters select{background:rgba(4,6,18,.55);border:1px solid var(--line);color:var(--ink);
  border-radius:9px;padding:7px 10px;font-size:11px;outline:none}
.filters input[type=text]{min-width:200px}
.filters input:focus,.filters select:focus{border-color:rgba(94,231,255,.45)}
.queue-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.qitem{padding:10px 11px;border:1px solid var(--line);border-radius:11px;margin-bottom:8px;
  background:rgba(6,8,22,.35);cursor:pointer;transition:.18s}
.qitem:hover{border-color:rgba(94,231,255,.36);background:rgba(94,231,255,.045)}
.qitem .head{display:flex;justify-content:space-between;gap:8px;font-size:11px;color:var(--muted)}
.qitem .body{font-size:12px;line-height:1.55;margin-top:4px;color:#d7ddfa}
.empty{padding:28px 12px;text-align:center;color:var(--dim);font-size:12px}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.src-card{border:1px solid var(--line);border-radius:13px;padding:12px;margin-bottom:10px;background:rgba(7,9,24,.36)}
.src-card .top{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}
.src-card .title{font-size:13px;font-weight:650;line-height:1.4}
.src-card .meta{font-size:10px;color:var(--muted);margin-top:5px;line-height:1.6;word-break:break-all}
.blockquote{margin:8px 0 0;padding:9px 11px;border-left:2px solid var(--cyan);background:rgba(94,231,255,.055);
  border-radius:0 8px 8px 0;color:#d9e1ff;font-size:12px;line-height:1.65;white-space:pre-wrap}
details{border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-top:12px;background:rgba(7,9,24,.32)}
summary{cursor:pointer;font-size:12px;color:#c6d0ff}
.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin-top:12px}
.form-grid .full{grid-column:1/-1}
.field label{display:block;font-size:10px;color:var(--muted);margin-bottom:4px;letter-spacing:.06em}
.field input,.field select,.field textarea{width:100%;background:rgba(3,5,16,.55);border:1px solid var(--line);
  color:var(--ink);border-radius:9px;padding:8px 9px;font-size:11px;outline:none}
.field textarea{resize:vertical;min-height:72px;line-height:1.5}
.field input:focus,.field select:focus,.field textarea:focus{border-color:rgba(94,231,255,.45)}
.spaces-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}
.space-card{border:1px solid var(--line);border-radius:16px;padding:15px;background:linear-gradient(145deg,rgba(31,36,78,.52),rgba(12,14,34,.4));position:relative;overflow:hidden}
.space-card.current{border-color:rgba(94,231,255,.42);box-shadow:0 0 36px rgba(94,231,255,.08)}
.space-card h4{margin:0 0 3px;font-size:14px}
.space-card .path{font-size:10px;color:var(--dim);line-height:1.5;word-break:break-all;margin:7px 0 11px}
.space-card .stats{display:flex;gap:14px;font-size:11px;color:var(--muted)}
.space-card .stats b{display:block;color:var(--ink);font-size:16px;margin-bottom:1px}
.space-card .foot{display:flex;justify-content:space-between;align-items:center;margin-top:13px}
.pre{white-space:pre-wrap;word-break:break-word;font-family:"Cascadia Code",Consolas,monospace;font-size:11px;
  line-height:1.65;color:#bfc9ff;background:rgba(4,6,18,.5);border:1px solid var(--line);border-radius:12px;padding:13px;overflow:auto}
.pill-row{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.drawer-scrim,.modal-scrim{position:fixed;inset:0;background:rgba(2,3,12,.62);backdrop-filter:blur(5px);z-index:40;opacity:0;pointer-events:none;transition:.22s}
.drawer-scrim.on,.modal-scrim.on{opacity:1;pointer-events:auto}
.drawer{position:fixed;top:0;right:0;height:100vh;width:min(620px,94vw);z-index:50;transform:translateX(104%);
  transition:transform .28s cubic-bezier(.2,.8,.2,1);background:linear-gradient(160deg,rgba(15,18,40,.98),rgba(8,10,26,.98));
  border-left:1px solid var(--line2);box-shadow:-30px 0 80px rgba(0,0,0,.5);display:flex;flex-direction:column}
.drawer.on{transform:none}
.drawer-head{padding:20px 22px 14px;border-bottom:1px solid var(--line);display:flex;gap:12px;justify-content:space-between;align-items:flex-start}
.drawer-head h3{margin:0;font-size:16px;line-height:1.45;word-break:break-word}
.drawer-body{padding:18px 22px 40px;overflow:auto}
.drawer-actions{display:flex;gap:7px;flex-wrap:wrap;margin:0 0 16px}
.kv{display:grid;grid-template-columns:100px 1fr;gap:6px 10px;font-size:11px;line-height:1.6;margin:10px 0}
.kv dt{color:var(--muted)} .kv dd{margin:0;color:#dfe5ff;word-break:break-word}
.section-title{font-size:11px;letter-spacing:.12em;color:var(--muted);margin:18px 0 8px;text-transform:uppercase}
.section-title:first-child{margin-top:0}
.modal{position:fixed;z-index:60;top:7vh;left:50%;transform:translate(-50%,10px) scale(.98);width:min(660px,92vw);
  max-height:86vh;overflow:auto;background:linear-gradient(155deg,rgba(18,21,46,.98),rgba(9,11,28,.98));
  border:1px solid var(--line2);border-radius:18px;box-shadow:0 30px 90px rgba(0,0,0,.55);padding:20px 22px;opacity:0;pointer-events:none;transition:.22s}
.modal.on{opacity:1;pointer-events:auto;transform:translate(-50%,0) scale(1)}
.modal h3{margin:0 0 2px;font-size:17px}
.modal .sub{color:var(--muted);font-size:11px;margin-bottom:12px}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,16px);z-index:80;background:rgba(15,18,40,.96);
  border:1px solid var(--line2);color:var(--ink);padding:10px 16px;border-radius:99px;font-size:12px;opacity:0;
  pointer-events:none;transition:.22s;box-shadow:var(--shadow)}
.toast.on{opacity:1;transform:translate(-50%,0)}
.graph-wrap{position:relative;border:1px solid var(--line);border-radius:18px;overflow:hidden;
  background:radial-gradient(600px 360px at 50% 40%,rgba(72,59,170,.18),transparent 70%),
  radial-gradient(520px 300px at 80% 80%,rgba(0,170,255,.10),transparent 70%),rgba(4,6,18,.40);
  box-shadow:var(--shadow);backdrop-filter:blur(12px)}
#graph{width:100%;height:540px;display:block;cursor:grab;touch-action:none}
#graph.drag{cursor:grabbing}
.gtip{position:absolute;display:none;pointer-events:none;background:rgba(8,10,24,.94);border:1px solid var(--line2);
  border-radius:8px;padding:6px 9px;font-size:11px;max-width:360px;line-height:1.5;box-shadow:0 10px 30px rgba(0,0,0,.4)}
.legend{font-size:10px;color:var(--muted);margin-top:9px;line-height:1.8}
.code-inline{font-family:"Cascadia Code",Consolas,monospace;background:rgba(124,110,255,.10);padding:1px 5px;border-radius:4px;color:#b7c4ff;font-size:11px}
@media(max-width:1040px){
  .side{width:190px;flex-basis:190px}.content{padding:20px 18px}.grid2,.two-col,.queue-grid{grid-template-columns:1fr}
  #globalSearch{display:none}.topbar{padding:0 18px}
}
@media(max-width:720px){
  .side{display:none}.app{display:block}.main{height:100vh}.hero{display:block}.cards{grid-template-columns:repeat(2,1fr)}
  #addBtn{display:none}.top-actions{gap:5px}
}
</style>
</head>
<body>
<div class="aurora"><i></i><i></i><i></i><i></i></div><div class="stars"></div>
<div class="app">
  <aside class="side">
    <div class="brand">
      <div class="logo" aria-hidden="true">
        <svg viewBox="0 0 32 32" fill="none">
          <defs>
            <linearGradient id="qmemBrand" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stop-color="#8b7cff"/><stop offset="1" stop-color="#3fd0c9"/>
            </linearGradient>
          </defs>
          <path d="M8 21L15 9l9 7" stroke="url(#qmemBrand)" stroke-width="1.8" stroke-linecap="round"/>
          <circle cx="8" cy="21" r="2.6" fill="#8b7cff"/>
          <circle cx="15" cy="9" r="3" fill="#3fd0c9"/>
          <circle cx="24" cy="16" r="2.6" fill="#f2c66d"/>
        </svg>
      </div>
      <div><b>qMemory</b><span>MEMORY NEBULA</span></div>
    </div>
    <div class="picker">
      <label>当前空间 / SPACE</label>
      <select id="spaceSel"></select>
      <div class="space-meta" id="spaceMeta">加载中…</div>
    </div>
    <nav class="nav">
      <button class="on" data-tab="dashboard">◈ 总览</button>
      <button data-tab="graph">✦ 星图</button>
      <button data-tab="memory">▦ 记忆库</button>
      <button data-tab="outcomes">◈ 结果复盘</button>
      <button data-tab="review">◎ 复核</button>
      <button data-tab="sources">⛁ 来源证据</button>
      <button data-tab="spaces">⌘ 项目与共享</button>
      <button data-tab="system">⚙ 系统 / API</button>
    </nav>
    <div class="side-foot">
      <div class="live"><span class="pulse"></span> DB ONLY · 单机</div>
      <div class="muted" id="sideVer"></div>
      <div class="muted" style="margin-top:4px"><a href="/ledger" target="_blank" rel="noopener" style="color:var(--muted);text-decoration:none">判断台账 ↗</a></div>
    </div>
  </aside>
  <main class="main">
    <header class="topbar">
      <div class="crumbs"><span class="space-title" id="spaceTitle">当前项目</span><span class="badge" id="scopeBadge">project</span><span class="badge db">DB ONLY</span><span class="badge ro" id="roBadge" style="display:none">READ ONLY</span></div>
      <div class="top-actions">
        <input id="globalSearch" type="text" placeholder="搜索记忆，Enter 聚焦记忆库">
        <button class="btn" id="refreshBtn" title="刷新">↻ 刷新</button>
        <button class="btn primary" id="addBtn">＋ 新记忆</button>
      </div>
    </header>
    <div class="content">
      <section id="tab-dashboard" class="tab on">
        <div class="hero"><div><h2>你的记忆，<em>正在发光</em></h2><p>数据库直读 · 星图可视化 · 复核与共享都在这里，不必再打开 Markdown。</p></div><div class="pill-row" id="dashPills"></div></div>
        <div class="cards" id="statCards"></div>
        <div class="grid2">
          <div class="panel"><h3>最亮的记忆 <small>按亮度排序</small></h3><div id="topNodes"></div></div>
          <div class="panel"><h3>星图健康度 <small>亮度 / 有效边 / 复核</small></h3><div class="health-wrap"><div class="ring" id="healthRing"><b id="healthNum">—</b><span>HEALTH</span></div><div class="health-copy" id="healthCopy"></div></div><div class="section-title">最近采用</div><div id="recentUses"></div></div>
        </div>
        <div class="panel" style="margin-top:16px"><h3>投研台账体检 <small>证伪 · 证据 · 结果覆盖率</small></h3><div id="ledgerHealth"></div></div>
      </section>

      <section id="tab-graph" class="tab">
        <div class="hero"><div><h2>记忆<em>星图</em></h2><p>节点大小 = 亮度；颜色 = kind；悬停点亮邻居，点击打开详情。</p></div></div>
        <div class="filters">
          <select id="gKind"><option value="">全部 kind</option><option>judgment</option><option>fact</option><option>entity</option><option>opinion</option><option>question</option></select>
          <select id="gScope"><option value="">全部 scope</option></select>
          <select id="gStage"><option value="active">active + settled</option><option value="">全部 stage</option></select>
          <select id="gLimit"><option value="400">显示 400 节点</option><option value="800">显示 800 节点</option><option value="0">全部节点</option></select>
          <input id="gSearch" type="text" placeholder="高亮 key / claim">
          <button class="btn tiny" id="gZoomIn">＋</button><button class="btn tiny" id="gZoomOut">－</button><button class="btn tiny" id="gFit">适配</button><button class="btn tiny" id="gReheat">重排</button><button class="btn tiny" id="gClear">清除高亮</button>
          <span class="muted" id="gInfo"></span>
        </div>
        <div class="graph-wrap"><canvas id="graph"></canvas><div class="gtip" id="gtip"></div></div>
        <div class="legend">拖节点 / 滚轮缩放 / 拖空白平移 · 点空白或按 Esc 取消高亮 · 边色：语义蓝 · 张力红 · 待解琥珀 · 共现灰</div>
      </section>

      <section id="tab-memory" class="tab">
        <div class="hero"><div><h2>记忆<em>库</em></h2><p>这里直接管理 DB 中的判断、事实、问题与条目。</p></div><div class="muted" id="memCount"></div></div>
        <div class="filters">
          <input id="mSearch" type="text" placeholder="按 key / claim / 标签筛选…">
          <select id="mKind"><option value="">全部 kind</option><option>judgment</option><option>fact</option><option>entity</option><option>opinion</option><option>question</option></select>
          <select id="mStage"><option value="">全部 stage</option><option value="active">active + settled</option><option>active</option><option>settled</option><option>superseded</option><option>retired</option></select>
          <select id="mVerdict"><option value="">全部 verdict</option><option>pending</option><option>supported</option><option>falsified</option></select>
        </div>
        <div class="panel" style="padding:8px 10px"><div id="memoryTable"></div></div>
      </section>

      <section id="tab-review" class="tab">
        <div class="hero"><div><h2>复核<em>队列</em></h2><p>open impacts → 到期断言 → stale 节点 → 孤儿断言。</p></div></div>
        <div class="queue-grid" id="queueGrid"></div>
      </section>

      <section id="tab-outcomes" class="tab">
        <div class="hero"><div><h2>结果与<em>复盘</em></h2><p>把一次判断放到时间轴上：收益、基准、alpha、回撤、催化剂与事后说明。</p></div></div>
        <div class="cards" id="outcomeCards"></div>
        <div class="panel" style="margin-top:16px;padding:8px 10px"><h3 style="padding:6px 4px 0">结果记录 <small>同 node / horizon / 评估日幂等更新</small></h3><div id="outcomeTable"></div></div>
        <details><summary>＋ 记录一次结果 / 复盘</summary>
          <div class="form-grid">
            <div class="field"><label>node key *</label><input id="outNode" placeholder="thesis.gm"></div>
            <div class="field"><label>outcome *</label><select id="outValue"><option>hit</option><option>miss</option><option>partial</option><option>neutral</option></select></div>
            <div class="field"><label>horizon</label><input id="outHorizon" value="1Y"></div>
            <div class="field"><label>evaluated_at</label><input id="outDate" placeholder="YYYY-MM-DD"></div>
            <div class="field"><label>return %</label><input id="outReturn" placeholder="12.5"></div>
            <div class="field"><label>benchmark %</label><input id="outBench" placeholder="5.0"></div>
            <div class="field"><label>alpha %（可空，自动差）</label><input id="outAlpha" placeholder="7.5"></div>
            <div class="field"><label>max drawdown %</label><input id="outDrawdown" placeholder="-8.0"></div>
            <div class="field"><label>catalyst hit</label><select id="outCatalyst"><option value="">未记录</option><option value="true">true</option><option value="false">false</option></select></div>
            <div class="field"><label>source id（可空）</label><input id="outSource" placeholder="1"></div>
            <div class="field full"><label>事后说明 note</label><textarea id="outNote"></textarea></div>
            <div class="field full"><button class="btn primary" id="addOutcomeBtn">写入结果</button></div>
          </div>
        </details>
      </section>

      <section id="tab-sources" class="tab">
        <div class="hero"><div><h2>来源与<em>证据</em></h2><p>把原文、引用和判断绑定起来；投研与学习共用同一层证据。</p></div></div>
        <div class="two-col">
          <div><div class="section-title">来源 sources</div><div id="sourceList"></div></div>
          <div><div class="section-title">证据 evidence</div><div class="panel" style="padding:8px 10px"><div id="evidenceList"></div></div></div>
        </div>
        <details><summary>＋ 添加来源</summary>
          <div class="form-grid">
            <div class="field full"><label>标题 *</label><input id="srcTitle" placeholder="2025 年报"></div>
            <div class="field"><label>kind</label><select id="srcKind"><option>filing</option><option>news</option><option>report</option><option>book</option><option>paper</option><option>note</option><option>dataset</option><option>other</option></select></div>
            <div class="field"><label>grade</label><select id="srcGrade"><option>A</option><option>B</option><option>C</option><option>D</option></select></div>
            <div class="field"><label>publisher</label><input id="srcPublisher" placeholder="公司公告"></div>
            <div class="field"><label>published_at</label><input id="srcDate" placeholder="2025-03-31"></div>
            <div class="field full"><label>url</label><input id="srcUrl" placeholder="https://…"></div>
            <div class="field full"><label>tags</label><input id="srcTags" placeholder="公司,年报"></div>
            <div class="field full"><label>正文 content</label><textarea id="srcContent"></textarea></div>
            <div class="field full"><button class="btn primary" id="addSourceBtn">写入来源</button></div>
          </div>
        </details>
        <details><summary>＋ 绑定证据</summary>
          <div class="form-grid">
            <div class="field"><label>node key *</label><input id="evNode" placeholder="thesis.gm"></div>
            <div class="field"><label>source id *</label><input id="evSource" placeholder="1"></div>
            <div class="field"><label>stance</label><select id="evStance"><option>supports</option><option>contradicts</option><option>context</option></select></div>
            <div class="field"><label>locator</label><input id="evLocator" placeholder="p.12"></div>
            <div class="field"><label>weight 0..1</label><input id="evWeight" placeholder="0.8"></div>
            <div class="field"><label>note</label><input id="evNote"></div>
            <div class="field full"><label>quote *</label><textarea id="evQuote"></textarea></div>
            <div class="field full"><button class="btn primary" id="addEvidenceBtn">绑定证据</button></div>
          </div>
        </details>
      </section>

      <section id="tab-spaces" class="tab">
        <div class="hero"><div><h2>项目与<em>共享</em></h2><p>每个项目独立 SQLite；shared / profile 是本机跨项目层。共享是显式复制，不移动、不串库。</p></div></div>
        <div class="spaces-grid" id="spacesGrid"></div>
        <div class="panel" style="margin-top:16px"><h3>注册本机项目 <small>只登记路径，不复制记忆</small></h3>
          <div class="form-grid"><div class="field"><label>项目根目录</label><input id="projPath" placeholder="D:\work\my-project"></div><div class="field"><label>标题（可选）</label><input id="projTitle"></div><div class="field full"><button class="btn primary" id="addProjectBtn">注册项目</button></div></div>
        </div>
      </section>

      <section id="tab-system" class="tab">
        <div class="hero"><div><h2>系统 / <em>公开 API</em></h2><p>DB 唯一真源；Python SDK 与本地 HTTP API 同源。</p></div></div>
        <div class="two-col">
          <div class="panel"><h3>系统信息</h3><div class="pre" id="systemInfo"></div></div>
          <div class="panel"><h3>Python SDK <small>from qmemory import QMemory</small></h3>
<pre class="pre">from qmemory import QMemory

with QMemory() as mem:
    mem.add("毛利率将回升", as_of="2026-12-20",
            falsified_by="连续两季下滑")
    mem.search("毛利率", k=5)
    mem.get("thesis.gm")

    # 只在显式授权时跨项目/共享域检索
    mem.search("估值", scopes=("project", "shared"))

    mem.promote("thesis.gm", to="shared")
    mem.export_bundle("qmemory.bundle.json")</pre>
          </div>
        </div>
        <div class="panel" style="margin-top:16px"><h3>本地 HTTP API <small>当前 serve 实例</small></h3>
          <div class="pre">GET  /api/overview?project=&lt;pid&gt;
GET  /api/nodes?q=&amp;kind=&amp;stage=
GET  /api/node?key=&lt;key&gt;
GET  /api/spaces
GET  /api/sources · /api/evidence
GET  /api/review-queue
POST /api/add · /api/review · /api/revise
POST /api/archive · /api/restore · /api/delete
POST /api/promote · /api/source/add · /api/evidence/add
所有写请求需 X-QMemory-Token（仅本机 loopback）。</div>
        </div>
      </section>
    </div>
  </main>
</div>

<div class="drawer-scrim" id="drawerScrim"></div>
<aside class="drawer" id="drawer"><div class="drawer-head"><h3 id="drawerTitle">记忆详情</h3><button class="btn tiny" id="drawerClose">×</button></div><div class="drawer-body" id="drawerBody"></div></aside>
<div class="modal-scrim" id="addScrim"></div>
<div class="modal" id="addModal"><h3>新增记忆</h3><div class="sub">默认写入当前空间；判断类记忆建议填写 as_of 与 falsified_by。</div>
  <div class="form-grid">
    <div class="field full"><label>claim *</label><textarea id="addClaim" placeholder="例如：毛利率将在 2027 年回升"></textarea></div>
    <div class="field"><label>key（可空，自动生成）</label><input id="addKey"></div>
    <div class="field"><label>kind</label><select id="addKind"><option>judgment</option><option>fact</option><option>entity</option><option>opinion</option><option>question</option></select></div>
    <div class="field"><label>title（可空）</label><input id="addTitle"></div>
    <div class="field"><label>as_of</label><input id="addAsOf" placeholder="2026-12-20"></div>
    <div class="field"><label>falsified_by</label><input id="addFalsified" placeholder="什么证据会证伪它"></div>
    <div class="field"><label>trigger</label><input id="addTrigger" placeholder="触发词，用 | 分隔"></div>
    <div class="field"><label>tags</label><input id="addTags" placeholder="投研,估值"></div>
    <div class="field full"><label>body</label><textarea id="addBody"></textarea></div>
    <div class="field full"><button class="btn primary" id="saveAdd">写入 DB</button> <button class="btn" id="cancelAdd">取消</button></div>
  </div>
</div>
<div class="toast" id="toast"></div>
<script>
const TOKEN="__TOKEN__", READONLY=__READONLY__;
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const S={space:{key:"current",project:null,domain:null,label:"当前项目"},spaces:[],tab:"dashboard",nodes:[],graph:null,detail:null,queue:null};
let G={data:null,r:null,v:{k:1,tx:0,ty:0},alpha:0,active:false,raf:0,sel:null,hover:null,drag:null,fitted:false};
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function qparam(){const p=[];if(S.space.project)p.push("project="+encodeURIComponent(S.space.project));else if(S.space.domain)p.push("domain="+encodeURIComponent(S.space.domain));return p}
function urlOf(path,extra){const p=qparam();for(const k in (extra||{})){const v=extra[k];if(v!==undefined&&v!==null&&v!=="")p.push(encodeURIComponent(k)+"="+encodeURIComponent(v));}return path+(p.length?"?"+p.join("&"):"")}
async function jget(path,extra){const r=await fetch(urlOf(path,extra));return r.json()}
async function jpost(path,body){const b=Object.assign({},body||{});if(S.space.project)b.project=S.space.project;else if(S.space.domain)b.domain=S.space.domain;const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-QMemory-Token":TOKEN},body:JSON.stringify(b)});return r.json()}
function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("on");clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove("on"),2600)}
function setSpace(sp){S.space={key:sp.key,project:sp.project||null,domain:sp.domain||null,label:sp.label||sp.title||sp.kind};$("#spaceTitle").textContent=S.space.label;$("#scopeBadge").textContent=S.space.domain||"project";G.data=null;G.r=null;G.sel=null;G.fitted=false;}
function spaceExtra(){return S.space.project?"project="+encodeURIComponent(S.space.project):(S.space.domain?"domain="+encodeURIComponent(S.space.domain):"")}
async function loadSpaces(){
  const rows=await jget("/api/spaces");S.spaces=rows||[];
  const sel=$("#spaceSel");sel.innerHTML="";
  let chosen=S.spaces.find(x=>x.key===S.space.key)||S.spaces.find(x=>x.current)||S.spaces[0];
  if(!chosen)chosen={key:"current",project:null,domain:null,label:"当前项目",kind:"project"};
  S.spaces.forEach(x=>{const o=document.createElement("option");o.value=x.key;o.textContent=(x.current?"● ":"")+x.label;sel.appendChild(o)});
  sel.value=chosen.key;setSpace(chosen);
  const c=chosen.counts||{};const h=chosen.health==null?"—":Number(chosen.health).toFixed(2);
  $("#spaceMeta").textContent="节点 "+(c.nodes||0)+" · 证据 "+(c.evidence||0)+" · 结果 "+(c.outcomes||0)+" · 健康 "+h;
  $("#scopeBadge").textContent=chosen.scope_kind||chosen.kind||"project";
}
async function loadOverview(){
  const [d,m]=await Promise.all([jget("/api/overview"),jget("/api/metrics")]);const c=d.counts||{},h=d.health==null?null:Number(d.health);
  $("#sideVer").textContent="v"+d.version;
  const healthVal=h==null?"—":(h*100).toFixed(0);
  $("#healthNum").textContent=healthVal==="—"?"—":healthVal+"%";
  const ring=$("#healthRing");if(h==null)ring.style.background="rgba(255,255,255,.08)";else ring.style.background="conic-gradient(from 210deg,var(--cyan),var(--violet) "+Math.max(8,Math.min(92,h*100))+"%,rgba(255,255,255,.08) 0)";
  $("#healthCopy").innerHTML="健康度 <strong>"+(h==null?"—":h.toFixed(2))+"</strong><br>节点 <strong>"+c.nodes+"</strong> · 边 <strong>"+c.edges+"</strong><br>来源 <strong>"+(c.sources||0)+"</strong> · 证据 <strong>"+(c.evidence||0)+"</strong><br>到期断言 <strong>"+d.due+"</strong>";
  const cards=[["节点",c.nodes||0,"记忆总数"],["边",c.edges||0,"关系网络"],["来源",c.sources||0,"sources"],["证据",c.evidence||0,"evidence"],["结果",c.outcomes||0,"outcomes"],["复核",c.reviews||0,"reviews"],["断言",c.asserts||0,"asserts"],["到期",d.due||0,"需要关注"]];
  $("#statCards").innerHTML=cards.map(x=>'<div class="card"><div class="num">'+esc(x[1])+'</div><div class="lab">'+esc(x[0])+'</div><div class="sub">'+esc(x[2])+'</div></div>').join("");
  $("#topNodes").innerHTML=numTable(d.top||[]);
  $$("#topNodes tr.click").forEach(tr=>tr.onclick=()=>openNode(tr.dataset.key));
  $("#recentUses").innerHTML=(d.recent_uses||[]).map(u=>'<div class="qitem" style="cursor:default"><div class="head"><span>'+esc(u.used_at)+'</span><span>'+esc(u.outcome)+'</span></div><div class="body"><span class="key">'+esc(u.key)+'</span></div></div>').join("")||'<div class="empty">还没有采用记录</div>';
  const mm=m.metrics||{};
  const p=v=>v==null?"—":(Number(v)*100).toFixed(1)+"%";
  const rows=[["证伪条件",mm.falsifier_coverage],["原文证据",mm.evidence_coverage],["结果覆盖",mm.outcome_coverage],["结果命中",mm.outcome_hit_rate]];
  let lh='<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px 20px">';
  for(const [lab,x] of rows){const v=x&&x.value;lh+='<div><div style="display:flex;justify-content:space-between;gap:8px;font-size:11px;color:var(--muted);margin-bottom:6px"><span>'+lab+'</span><span>'+p(v)+'</span></div><div class="bar"><i style="width:'+(v==null?0:Math.max(0,Math.min(100,Math.round(Number(v)*100)))+'%')+'"></i></div></div>'}
  const alpha=mm.outcome_avg_alpha&&mm.outcome_avg_alpha.value;
  lh+='<div><div class="muted" style="font-size:11px">平均超额收益</div><div style="font-size:19px;font-weight:700;margin-top:3px">'+(alpha==null?"—":Number(alpha).toFixed(2)+" pp")+'</div></div></div>';
  $("#ledgerHealth").innerHTML=lh;
}
function numTable(rows){if(!rows||!rows.length)return '<div class="empty">还没有节点</div>';let h='<table><tr><th>key</th><th>kind</th><th>verdict</th><th>亮度</th><th>标题</th></tr>';rows.forEach(n=>{h+='<tr class="click" data-key="'+esc(n.key)+'"><td><span class="key">'+esc(n.key)+'</span></td><td>'+kindChip(n.kind)+'</td><td>'+verdictChip(n.verdict)+'</td><td><div class="bar"><i style="width:'+Math.round((n.brightness||0)*100)+'%"></i></div><span class="muted">'+Number(n.brightness||0).toFixed(2)+'</span></td><td>'+esc((n.title||n.claim||"").slice(0,70))+'</td></tr>'});return h+'</table>'}
function kindChip(k){const c={judgment:"cyan",fact:"green",entity:"",opinion:"amber",question:"pink"}[k]||"";return '<span class="chip '+c+'">'+esc(k||"—")+'</span>'}
function verdictChip(v){const c={supported:"green",falsified:"red",pending:"amber"}[v]||"";return '<span class="chip '+c+'">'+esc(v||"pending")+'</span>'}
function stageChip(s){return '<span class="chip">'+esc(s||"—")+'</span>'}
async function loadMemory(){
  const extra={limit:500};const d=await jget("/api/nodes",extra);S.nodes=d||[];
  const q=($("#mSearch").value||"").toLowerCase(),k=$("#mKind").value,st=$("#mStage").value,v=$("#mVerdict").value;
  const rows=S.nodes.filter(n=>(!k||n.kind===k)&&(!st||(st==="active"?(n.stage==="active"||n.stage==="settled"):n.stage===st))&&(!v||n.verdict===v)&&(!q||[n.key,n.title,n.claim,n.tags,n.trigger,n.entities].join(" ").toLowerCase().includes(q)));
  $("#memCount").textContent=rows.length+" 条";
  if(!rows.length){$("#memoryTable").innerHTML='<div class="empty">没有匹配的记忆</div>';return}
  let h='<table><thead><tr><th>key</th><th>记忆</th><th>kind</th><th>verdict</th><th>stage</th><th>亮度</th><th>as_of</th></tr></thead><tbody>';
  rows.forEach(n=>{h+='<tr class="click" data-key="'+esc(n.key)+'"><td><span class="key">'+esc(n.key)+'</span></td><td><div class="claim">'+esc(n.claim||"")+'</div><div class="muted">'+esc((n.title||"")+(n.tags?" · "+n.tags:""))+'</div></td><td>'+kindChip(n.kind)+'</td><td>'+verdictChip(n.verdict)+'</td><td>'+stageChip(n.stage)+'</td><td><div class="bar"><i style="width:'+Math.round((n.brightness||0)*100)+'%"></i></div></td><td>'+esc(n.as_of||"—")+'</td></tr>'});
  $("#memoryTable").innerHTML=h+'</tbody></table>';
  $$("#memoryTable tr.click").forEach(tr=>tr.onclick=()=>openNode(tr.dataset.key));
}
async function loadReview(){
  const d=await jget("/api/review-queue");S.queue=d;const g=$("#queueGrid");
  const parts=[];
  parts.push(queueBox("open impacts",d.open_impacts||[],x=>'<span class="key">'+esc(x.source_key)+'</span> → <span class="key">'+esc(x.target_key)+'</span><br><span class="muted">'+esc(x.reason||"")+'</span>',x=>x.source_key));
  parts.push(queueBox("到期断言",d.due_asserts||[],x=>'<span class="key">'+esc(x.key||"—")+'</span> · <span class="key">'+esc(x.text||"")+'</span><br><span class="muted">due '+esc(x.due||"—")+'</span>',x=>x.key));
  parts.push(queueBox("stale 节点",d.stale_nodes||[],x=>'<span class="key">'+esc(x.key||"")+'</span><br><span class="muted">'+esc(x.claim||"")+'</span>',x=>x.key));
  parts.push(queueBox("孤儿断言",d.orphaned_asserts||[],x=>'<span class="key">'+esc(x.key||"—")+'</span> · '+esc(x.text||"")+'<br><span class="muted">due '+esc(x.due||"—")+'</span>',x=>x.key));
  g.innerHTML=parts.join("");
  g.querySelectorAll(".qitem").forEach(el=>el.onclick=()=>{if(el.dataset.key)openNode(el.dataset.key)});
}
async function loadOutcomes(){
  const [rows,m]=await Promise.all([jget("/api/outcomes",{limit:500}),jget("/api/metrics")]);
  const mm=m.metrics||{};
  const n=(rows||[]).length;
  const hit=(rows||[]).filter(r=>r.outcome==="hit").length;
  const alphas=(rows||[]).filter(r=>r.alpha_pct!=null).map(r=>Number(r.alpha_pct));
  const avgAlpha=alphas.length?alphas.reduce((a,b)=>a+b,0)/alphas.length:null;
  const cov=mm.outcome_coverage&&mm.outcome_coverage.value;
  $("#outcomeCards").innerHTML=[["评估",n,"outcomes"],["命中",n?((hit/n)*100).toFixed(0)+"%":"—","hit / all"],["结果覆盖",cov==null?"—":(cov*100).toFixed(0)+"%","judgment nodes"],["平均 alpha",avgAlpha==null?"—":avgAlpha.toFixed(2)+" pp","evaluated"]].map(x=>'<div class="card"><div class="num">'+esc(x[1])+'</div><div class="lab">'+esc(x[0])+'</div><div class="sub">'+esc(x[2])+'</div></div>').join("");
  if(!n){$("#outcomeTable").innerHTML='<div class="empty">还没有结果记录</div>';return}
  let h='<table><thead><tr><th>node</th><th>horizon</th><th>evaluated</th><th>outcome</th><th>return</th><th>bench</th><th>alpha</th><th>drawdown</th><th>catalyst</th><th>note</th></tr></thead><tbody>';
  (rows||[]).forEach(o=>{h+='<tr class="click" data-key="'+esc(o.node_key)+'"><td><span class="key">'+esc(o.node_key)+'</span></td><td>'+esc(o.horizon||"—")+'</td><td>'+esc(o.evaluated_at||"—")+'</td><td><span class="chip '+(o.outcome==="hit"?"green":(o.outcome==="miss"?"red":"amber"))+'">'+esc(o.outcome)+'</span></td><td>'+(o.return_pct==null?"—":Number(o.return_pct).toFixed(2))+'</td><td>'+(o.benchmark_return_pct==null?"—":Number(o.benchmark_return_pct).toFixed(2))+'</td><td>'+(o.alpha_pct==null?"—":Number(o.alpha_pct).toFixed(2))+'</td><td>'+(o.max_drawdown_pct==null?"—":Number(o.max_drawdown_pct).toFixed(2))+'</td><td>'+(o.catalyst_hit==null?"—":(o.catalyst_hit?"true":"false"))+'</td><td class="claim">'+esc(o.note||"")+'</td></tr>'});
  $("#outcomeTable").innerHTML=h+'</tbody></table>';
  $$("#outcomeTable tr.click").forEach(tr=>tr.onclick=()=>openNode(tr.dataset.key));
}
function queueBox(title,rows,render,keyOf){let h='<div class="panel"><h3>'+esc(title)+' <small>'+rows.length+'</small></h3>';if(!rows.length)return h+'<div class="empty">清空</div></div>';rows.forEach(x=>{const k=keyOf(x);h+='<div class="qitem" '+(k?'data-key="'+esc(k)+'"':'')+'>'+render(x)+'</div>'});return h+'</div>'}
async function loadSources(){
  const [s,e]=await Promise.all([jget("/api/sources"),jget("/api/evidence")]);
  $("#sourceList").innerHTML=(s||[]).map(x=>'<div class="src-card"><div class="top"><div><div class="title">'+esc(x.title)+'</div><div class="meta">#'+esc(x.id)+' · '+esc(x.kind)+' / '+esc(x.grade)+' · '+esc(x.publisher||"—")+'</div></div><span class="chip">'+esc(x.grade||"")+'</span></div><div class="meta">'+esc(x.published_at||"—")+' · '+esc(x.url||"—")+'</div>'+(x.content?'<details><summary>查看正文</summary><div class="blockquote">'+esc(x.content)+'</div></details>':'')+'</div>').join("")||'<div class="empty">还没有来源</div>';
  let h='<table><tr><th>node</th><th>来源</th><th>stance</th><th>quote</th><th>locator</th><th>weight</th></tr>';
  (e||[]).forEach(x=>{h+='<tr class="click" data-key="'+esc(x.node_key)+'"><td><span class="key">'+esc(x.node_key)+'</span></td><td>'+esc(x.source_title||("#"+x.source_id))+'<br><span class="muted">'+esc(x.source_grade||"")+'</span></td><td><span class="chip">'+esc(x.stance)+'</span></td><td class="claim">'+esc(x.quote||"")+'</td><td>'+esc(x.locator||"—")+'</td><td>'+Number(x.weight||0).toFixed(2)+'</td></tr>'});
  $("#evidenceList").innerHTML=(e||[]).length?h+'</table>':'<div class="empty">还没有证据绑定</div>';
  $$("#evidenceList tr.click").forEach(tr=>tr.onclick=()=>openNode(tr.dataset.key));
}
async function loadSpacesPage(){
  await loadSpaces();const g=$("#spacesGrid");
  g.innerHTML=(S.spaces||[]).map(s=>{const c=s.counts||{},h=s.health==null?"—":Number(s.health).toFixed(2);return '<div class="space-card '+(s.current?"current":"")+'"><div class="pill-row"><span class="chip '+(s.kind==="project"?"cyan":"")+'">'+esc(s.kind)+'</span>'+(s.current?'<span class="chip green">当前</span>':'')+'</div><h4>'+esc(s.label)+'</h4><div class="path">'+esc(s.path)+'</div><div class="stats"><div><b>'+(c.nodes||0)+'</b>节点</div><div><b>'+(c.sources||0)+'</b>来源</div><div><b>'+(c.evidence||0)+'</b>证据</div><div><b>'+h+'</b>健康</div></div><div class="foot"><span class="muted">'+(s.exists?"按本机路径打开":"库不存在")+'</span><button class="btn tiny" data-space="'+esc(s.key)+'">切换到此空间</button></div></div>'}).join("");
  g.querySelectorAll("[data-space]").forEach(b=>b.onclick=()=>{const sp=S.spaces.find(x=>x.key===b.dataset.space);if(sp){setSpace(sp);$("#drawer").classList.remove("on");$("#drawerScrim").classList.remove("on");switchTab("dashboard")}});
}
function switchTab(tab){
  S.tab=tab;$$(".nav button").forEach(b=>b.classList.toggle("on",b.dataset.tab===tab));
  $$(".tab").forEach(x=>x.classList.remove("on"));$("#tab-"+tab).classList.add("on");
  if(tab==="graph"){loadGraph()}else{stopGraph()}
  if(tab==="dashboard")loadOverview();if(tab==="memory")loadMemory();if(tab==="outcomes")loadOutcomes();if(tab==="review")loadReview();if(tab==="sources")loadSources();if(tab==="spaces")loadSpacesPage();if(tab==="system")loadSystem();
}
async function loadSystem(){const s=await jget("/api/system");$("#systemInfo").textContent=JSON.stringify(s,null,2)}
function canvasSize(){const c=$("#graph"),r=c.getBoundingClientRect();return {w:r.width||900,h:r.height||540}}
function gresize(){const c=$("#graph"),dpr=window.devicePixelRatio||1,s=canvasSize();if(c.width!==Math.round(s.w*dpr)||c.height!==Math.round(s.h*dpr)){c.width=Math.round(s.w*dpr);c.height=Math.round(s.h*dpr)}return {w:s.w,h:s.h,dpr:dpr}}
const KC={judgment:"#6ea8ff",fact:"#64e6c4",entity:"#c08cff",opinion:"#ffc46b",question:"#ff6d8d"};
const EC={semantic:"#6da8ff",tension:"#ff5da2",pending:"#ffc857",cooccur:"#8d96bb"};
function applyGraphFilters(){
  if(!G.data)return;
  const fk=$("#gKind").value,fs=$("#gScope").value,fst=$("#gStage").value;
  const nodes=G.data.nodes.filter(n=>{
    if(fk&&n.kind!==fk)return false;if(fs&&(n.scope||"default")!==fs)return false;
    if(fst==="active"&&!(n.stage==="active"||n.stage==="settled"))return false;return true});
  const ks=new Set(nodes.map(n=>n.key));const edges=G.data.edges.filter(e=>ks.has(e.a)&&ks.has(e.b));
  const old=new Map((G.r?G.r.nodes:[]).map(n=>[n.key,n]));
  nodes.forEach((n,i)=>{const o=old.get(n.key);if(o&&Number.isFinite(o.x)){n.x=o.x;n.y=o.y;n.vx=o.vx||0;n.vy=o.vy||0}else{const a=(i/Math.max(1,nodes.length))*Math.PI*2;n.x=Math.cos(a)*160+(Math.random()-.5)*40;n.y=Math.sin(a)*160+(Math.random()-.5)*40;n.vx=0;n.vy=0}n.fx=null;n.fy=null});
  const by=new Map(nodes.map(n=>[n.key,n]));edges.forEach(e=>{e.s=by.get(e.a);e.t=by.get(e.b)});
  G.r={nodes:nodes,edges:edges};G.alpha=.9;if(!G.fitted)fitGraph();updateGInfo();render()
}
function updateGInfo(){const el=$("#gInfo");if(!el||!G.r)return;const total=G.data&&G.data.total_nodes?G.data.total_nodes:G.r.nodes.length;el.textContent="节点 "+G.r.nodes.length+(total>G.r.nodes.length?" / "+total:"")+" · 边 "+G.r.edges.length+" · 缩放 "+G.v.k.toFixed(2)+"×"}
function fitGraph(){if(!G.r||!G.r.nodes.length)return;const s=canvasSize(),xs=G.r.nodes.map(n=>n.x),ys=G.r.nodes.map(n=>n.y);const minx=Math.min.apply(null,xs),maxx=Math.max.apply(null,xs),miny=Math.min.apply(null,ys),maxy=Math.max.apply(null,ys);const w=Math.max(80,maxx-minx),h=Math.max(80,maxy-miny);G.v.k=Math.max(.25,Math.min(2,Math.min((s.w-120)/w,(s.h-120)/h)));G.v.tx=s.w/2-(minx+maxx)/2*G.v.k;G.v.ty=s.h/2-(miny+maxy)/2*G.v.k;G.fitted=true;updateGInfo()}
function stepSim(){if(!G.r)return;const N=G.r.nodes,E=G.r.edges,a0=G.alpha;for(let i=0;i<N.length;i++){const a=N[i];for(let j=i+1;j<N.length;j++){const b=N[j];let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy;if(d2<1)d2=1;if(d2>60000)continue;const d=Math.sqrt(d2),f=Math.min(2200/d2,5)*a0;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}}for(const e of E){const a=e.s,b=e.t;let dx=b.x-a.x,dy=b.y-a.y;const d=Math.sqrt(dx*dx+dy*dy)+.01,L=90-Math.min(40,(e.weight||0)*30),f=(d-L)*.02*a0;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}for(const a of N){if(a.fx!=null){a.x=a.fx;a.y=a.fy;a.vx=0;a.vy=0;continue}a.vx-=.0015*a.x*a0;a.vy-=.0015*a.y*a0;a.vx*=.84;a.vy*=.84;a.x+=a.vx;a.y+=a.vy}G.alpha=Math.max(0,a0*.992-.0004)}
function render(){if(!G.r)return;const gz=gresize(),c=$("#graph"),ctx=c.getContext("2d"),dpr=gz.dpr;ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,gz.w,gz.h);const focus=G.sel||G.hover;let fset=null;if(focus){fset=new Set([focus]);for(const e of G.r.edges){if(e.a===focus)fset.add(e.b);if(e.b===focus)fset.add(e.a)}}
  for(const e of G.r.edges){const hot=focus&&(e.a===focus||e.b===focus);ctx.globalAlpha=focus?(hot?.95:.07):.42;ctx.strokeStyle=EC[e.kind4]||"#8d96bb";ctx.lineWidth=Math.max(.5,.5+Math.min(3,(e.weight||0)*2.2));ctx.shadowColor=EC[e.kind4]||"#8d96bb";ctx.shadowBlur=hot?16:5;ctx.beginPath();ctx.moveTo(e.s.x*G.v.k+G.v.tx,e.s.y*G.v.k+G.v.ty);ctx.lineTo(e.t.x*G.v.k+G.v.tx,e.t.y*G.v.k+G.v.ty);ctx.stroke()}
  ctx.shadowBlur=0;const q=($("#gSearch").value||"").trim().toLowerCase();
  for(const n of G.r.nodes){const sx=n.x*G.v.k+G.v.tx,sy=n.y*G.v.k+G.v.ty;if(sx<-60||sy<-60||sx>gz.w+60||sy>gz.h+60)continue;const r=(4+11*(n.brightness||0))*Math.max(.62,Math.min(2.3,G.v.k));const dim=fset&&!fset.has(n.key);const hit=q&&((n.key||"").toLowerCase().includes(q)||(n.claim||"").toLowerCase().includes(q));const col=hit?"#ffd166":(KC[n.kind]||"#8d96bb");ctx.globalAlpha=dim?.11:((n.stage==="active"||n.stage==="settled")?.96:.42);const grad=ctx.createRadialGradient(sx,sy,0,sx,sy,r*2.4);grad.addColorStop(0,"#fff");grad.addColorStop(.18,col);grad.addColorStop(1,"rgba(0,0,0,0)");ctx.fillStyle=grad;ctx.shadowColor=col;ctx.shadowBlur=hit?26:14;ctx.beginPath();ctx.arc(sx,sy,r*2,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;ctx.fillStyle=col;ctx.beginPath();ctx.arc(sx,sy,r*.62,0,Math.PI*2);ctx.fill();if(n.key===G.sel){ctx.globalAlpha=1;ctx.lineWidth=2;ctx.strokeStyle="#fff";ctx.beginPath();ctx.arc(sx,sy,r+5,0,Math.PI*2);ctx.stroke()}}
  ctx.globalAlpha=1;ctx.font='11px -apple-system,"Segoe UI","Microsoft YaHei",sans-serif';ctx.textBaseline="middle";
  for(const n of G.r.nodes){if(G.v.k<.5&&n.key!==G.sel&&n.key!==G.hover)continue;if(fset&&!fset.has(n.key))continue;const r=(4+11*(n.brightness||0))*Math.max(.62,Math.min(2.3,G.v.k));const sx=n.x*G.v.k+G.v.tx+r+4,sy=n.y*G.v.k+G.v.ty;ctx.fillStyle=n.key===G.sel?"#fff":"#aeb9e8";ctx.fillText(n.key,sx,sy)}
}
function pickNode(mx,my){if(!G.r)return null;let best=null,bd=1e9;for(const n of G.r.nodes){const sx=n.x*G.v.k+G.v.tx,sy=n.y*G.v.k+G.v.ty,r=(4+11*(n.brightness||0))*Math.max(.62,Math.min(2.3,G.v.k))+8;const d2=(mx-sx)*(mx-sx)+(my-sy)*(my-sy);if(d2<=r*r&&d2<bd){bd=d2;best=n}}return best}
function bindGraph(){const c=$("#graph");if(c.dataset.bound==="1")return;c.dataset.bound="1";const xy=e=>{const r=c.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
  c.addEventListener("wheel",e=>{e.preventDefault();const m=xy(e),k2=Math.max(.2,Math.min(6,G.v.k*Math.exp(-e.deltaY*.0012)));G.v.tx=m[0]-(m[0]-G.v.tx)*(k2/G.v.k);G.v.ty=m[1]-(m[1]-G.v.ty)*(k2/G.v.k);G.v.k=k2;updateGInfo();render()},{passive:false});
  c.addEventListener("pointerdown",e=>{const m=xy(e),hit=pickNode(m[0],m[1]);if(hit){G.drag={kind:"node",node:hit,moved:false,ox:m[0],oy:m[1]};hit.fx=hit.x;hit.fy=hit.y}else{G.drag={kind:"pan",moved:false,ox:m[0],oy:m[1],tx:G.v.tx,ty:G.v.ty}};c.setPointerCapture(e.pointerId);G.alpha=Math.max(G.alpha,.35)});
  c.addEventListener("pointermove",e=>{const m=xy(e);if(G.drag){if(Math.abs(m[0]-G.drag.ox)+Math.abs(m[1]-G.drag.oy)>3)G.drag.moved=true;if(G.drag.kind==="node"){G.drag.node.fx=(m[0]-G.v.tx)/G.v.k;G.drag.node.fy=(m[1]-G.v.ty)/G.v.k;G.alpha=Math.max(G.alpha,.25)}else{G.v.tx=G.drag.tx+(m[0]-G.drag.ox);G.v.ty=G.drag.ty+(m[1]-G.drag.oy)}render();return}const hit=pickNode(m[0],m[1]),key=hit?hit.key:null;if(key!==G.hover){G.hover=key;render()}const tip=$("#gtip");if(tip){if(hit){tip.style.display="block";tip.style.left=(m[0]+14)+"px";tip.style.top=(m[1]+10)+"px";tip.textContent=hit.key+" — "+(hit.title||hit.claim||"")}else tip.style.display="none"}c.style.cursor=hit?"pointer":"grab"});
  const end=()=>{if(!G.drag)return;const d=G.drag;G.drag=null;if(d.kind==="node"){d.node.fx=null;d.node.fy=null;if(!d.moved){G.sel=d.node.key;openNode(d.node.key)}}else if(!d.moved){G.sel=null;G.hover=null}render()};c.addEventListener("pointerup",end);c.addEventListener("pointercancel",end);
  c.addEventListener("pointerleave",()=>{if(!G.drag){G.hover=null;$("#gtip").style.display="none";render()}});
  ["gKind","gScope","gStage"].forEach(id=>$("#"+id).onchange=applyGraphFilters);$("#gSearch").oninput=render;window.addEventListener("resize",()=>{if(G.active)render()});
}
function graphLoop(){if(!G.active)return;if(G.alpha>.01)stepSim();render();G.raf=requestAnimationFrame(graphLoop)}
function startGraph(){if(G.active)return;G.active=true;G.raf=requestAnimationFrame(graphLoop)}
function stopGraph(){G.active=false;if(G.raf)cancelAnimationFrame(G.raf)}
async function loadGraph(){const lim=$("#gLimit")?$("#gLimit").value:"400";G.data=await jget("/api/graph",{limit:lim});const scopes=[...new Set((G.data.nodes||[]).map(n=>n.scope||"default"))].sort();const sel=$("#gScope");sel.innerHTML='<option value="">全部 scope</option>'+scopes.map(s=>'<option>'+esc(s)+'</option>').join("");bindGraph();applyGraphFilters();startGraph()}
async function openNode(key){
  const d=await jget("/api/node",{key:key});if(!d||d.error){toast("节点不存在");return}S.detail=d;const n=d.node;
  $("#drawerTitle").innerHTML='<span class="key">'+esc(n.key)+'</span> '+esc(n.title||"");$("#drawer").classList.add("on");$("#drawerScrim").classList.add("on");
  let h='<div class="pill-row">'+kindChip(n.kind)+verdictChip(n.verdict)+stageChip(n.stage)+'<span class="chip">'+esc(n.scope||"project")+'</span><span class="chip">★ '+(n.stars||1)+'</span></div>';
  h+='<div class="blockquote" style="margin-top:12px">'+esc(n.claim||"")+'</div>';
  if(!READONLY){
    let acts='';
    if(n.stage==='active'||n.stage==='settled') acts+='<button class="btn tiny good" data-act="supported">✓ supported</button><button class="btn tiny danger" data-act="falsified">✕ falsified</button><button class="btn tiny" data-act="reopen">↺ reopen</button><button class="btn tiny danger" data-act="archive">归档</button><button class="btn tiny danger" data-act="delete">软删除</button>';
    else if(n.stage==='retired') acts+='<button class="btn tiny good" data-act="restore">↺ 恢复</button>';
    else acts+='<button class="btn tiny danger" data-act="archive">归档</button><button class="btn tiny danger" data-act="delete">软删除</button>';
    acts+='<button class="btn tiny" data-act="shared">⇧ shared</button><button class="btn tiny" data-act="profile">⇧ profile</button>';
    h+='<div class="drawer-actions" style="margin-top:14px">'+acts+'</div>';
  }
  h+='<dl class="kv"><dt>title</dt><dd>'+esc(n.title||"—")+'</dd><dt>kind / scope</dt><dd>'+esc(n.kind)+' / '+esc(n.scope||"project")+'</dd><dt>as_of</dt><dd>'+esc(n.as_of||"—")+'</dd><dt>falsified_by</dt><dd>'+esc(n.falsified_by||"—")+'</dd><dt>confidence</dt><dd>'+esc(n.confidence==null?"—":Number(n.confidence).toFixed(2))+'</dd><dt>亮度 / hits</dt><dd>'+Number(n.brightness||0).toFixed(2)+' / '+esc(n.hits)+' shown '+esc(n.shown)+'</dd><dt>tags / trigger</dt><dd>'+esc(n.tags||"—")+' / '+esc(n.trigger||"—")+'</dd>'+(n.origin?'<dt>origin</dt><dd>'+esc(n.origin)+'</dd>':'')+'</dl>';
  if(n.body)h+='<div class="section-title">正文</div><div class="blockquote">'+esc(n.body)+'</div>';
  h+='<div class="section-title">证据 '+(d.evidence||[]).length+'</div>';if(!(d.evidence||[]).length)h+='<div class="empty">还没有证据</div>';else h+='<div class="panel" style="padding:8px 10px"><table><tr><th>来源</th><th>stance</th><th>quote</th><th>locator</th><th>weight</th></tr>'+(d.evidence||[]).map(e=>'<tr><td><b>'+esc(e.source_title||("#"+e.source_id))+'</b><br><span class="muted">'+esc(e.source_kind||"")+' / '+esc(e.source_grade||"")+'</span></td><td><span class="chip">'+esc(e.stance)+'</span></td><td class="claim">'+esc(e.quote||"")+'</td><td>'+esc(e.locator||"—")+'</td><td>'+Number(e.weight||0).toFixed(2)+'</td></tr>').join("")+'</table></div>';
  if((d.outcomes||[]).length)h+='<div class="section-title">结果 '+(d.outcomes||[]).length+'</div>'+(d.outcomes||[]).map(o=>'<div class="qitem" style="cursor:default"><div class="head"><span>'+esc(o.horizon)+' · '+esc(o.evaluated_at)+'</span><span>'+esc(o.outcome)+'</span></div><div class="body">ret '+(o.return_pct==null?"—":Number(o.return_pct).toFixed(2))+'% · alpha '+(o.alpha_pct==null?"—":Number(o.alpha_pct).toFixed(2))+'pp'+(o.note?'<br><span class="muted">'+esc(o.note)+'</span>':'')+'</div></div>').join("");
  if((d.sources||[]).length){h+='<div class="section-title">来源原文</div>';h+=(d.sources||[]).map(s=>'<details><summary>'+esc(s.title)+' <span class="muted">'+esc(s.kind)+' / '+esc(s.grade)+'</span></summary><div class="meta">'+esc(s.publisher||"")+' · '+esc(s.url||"")+'</div><div class="blockquote">'+esc(s.content||"（无正文）")+'</div></details>').join("")}
  if((d.edges||[]).length)h+='<div class="section-title">边 '+(d.edges||[]).length+'</div>'+(d.edges||[]).map(e=>'<div class="qitem" data-key="'+esc(e.a===key?e.b:e.a)+'"><div class="head"><span>'+esc(e.rel)+' '+esc(e.kind4)+'</span><span>w '+Number(e.weight||0).toFixed(2)+'</span></div><div class="body">'+esc(e.a===key?"→ "+e.b:"← "+e.a)+'</div></div>').join("");
  if((d.asserts||[]).length)h+='<div class="section-title">断言 '+(d.asserts||[]).length+'</div>'+(d.asserts||[]).map(a=>'<div class="qitem" style="cursor:default"><div class="head"><span>#'+esc(a.id)+'</span><span>'+esc(a.status)+'</span></div><div class="body">'+esc(a.text)+'<br><span class="muted">due '+esc(a.due||"—")+'</span></div></div>').join("");
  if((d.reviews||[]).length)h+='<div class="section-title">复核 '+(d.reviews||[]).length+'</div>'+(d.reviews||[]).map(r=>'<div class="qitem" style="cursor:default"><div class="head"><span>#'+esc(r.id)+' '+esc(r.decision)+'</span><span>'+esc(r.created_at)+'</span></div><div class="body">'+esc(r.evidence||"")+(r.note?'<br><span class="muted">'+esc(r.note)+'</span>':'')+'</div></div>').join("");
  if((d.impacts||[]).length)h+='<div class="section-title">影响 '+(d.impacts||[]).length+'</div>'+(d.impacts||[]).map(i=>'<div class="qitem" data-key="'+esc(i.source_key===key?i.target_key:i.source_key)+'"><div class="head"><span>'+esc(i.reason)+' · '+esc(i.status)+'</span><span>'+esc(i.created_at||"")+'</span></div><div class="body">'+esc(i.source_key)+' → '+esc(i.target_key)+'</div></div>').join("");
  $("#drawerBody").innerHTML=h;
  $$("#drawerBody [data-key]").forEach(el=>el.onclick=()=>openNode(el.dataset.key));
  $$("#drawerBody [data-act]").forEach(b=>b.onclick=()=>drawerAction(n.key,b.dataset.act));
}
function closeDrawer(){$("#drawer").classList.remove("on");$("#drawerScrim").classList.remove("on")}
async function drawerAction(key,act){
  if(READONLY)return;
  if(act==="supported"||act==="falsified"||act==="reopen"){
    const ev=prompt(act==="reopen"?"reopen 的证据（必填）":"复核证据（必填）","");if(ev===null)return;if(!ev.trim()){toast("证据不能为空");return}
    const note=prompt(act==="reopen"?"复核说明（必填）":"备注（可空）",act==="reopen"?"重新复核":"")||"";
    let aid="";if(act!=="reopen"){const pend=(S.detail&&S.detail.asserts||[]).filter(a=>a.status==="pending");aid=prompt("可选：关联断言 id（留空则按节点复核）",pend.length?String(pend[0].id):"")||""}
    const r=await jpost("/api/review",{key:key,decision:act,evidence:ev,note:note,assert_id:aid||null});
    if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已"+act);await loadSpaces();openNode(key);return;
  }
  if(act==="shared"||act==="profile"){const r=await jpost("/api/promote",{key:key,to:act});if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已共享到 "+act+"（来源 "+r.sources+" / 证据 "+r.evidence+"）");await loadSpaces();return}
  if(act==="archive"||act==="delete"){
    const reason=prompt(act==="archive"?"归档原因":"删除原因","");if(reason===null)return;
    if(!confirm("确认"+(act==="archive"?"归档":"软删除")+" "+key+"？历史仍会保留。"))return;
    const r=await jpost(act==="archive"?"/api/archive":"/api/delete",{key:key,reason:reason});if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已处理");await loadSpaces();openNode(key);return;
  }
  if(act==="restore"){const r=await jpost("/api/restore",{key:key});if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已恢复");await loadSpaces();openNode(key);return}
}
function openAdd(){$("#addScrim").classList.add("on");$("#addModal").classList.add("on");$("#addClaim").focus()}
function closeAdd(){$("#addScrim").classList.remove("on");$("#addModal").classList.remove("on")}
async function saveAdd(){
  const b={claim:$("#addClaim").value,key:$("#addKey").value||null,kind:$("#addKind").value,title:$("#addTitle").value||null,as_of:$("#addAsOf").value||null,falsified_by:$("#addFalsified").value||null,trigger:$("#addTrigger").value||null,tags:$("#addTags").value,body:$("#addBody").value||null};
  if(!b.claim.trim()){toast("claim 不能为空");return}
  const r=await jpost("/api/add",b);if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已写入 "+r.key);closeAdd();if(S.tab==="memory")loadMemory();if(S.tab==="graph"){G.data=null;loadGraph()}loadSpaces();
}
async function addSource(){
  const b={title:$("#srcTitle").value,kind:$("#srcKind").value,grade:$("#srcGrade").value,publisher:$("#srcPublisher").value,url:$("#srcUrl").value,published_at:$("#srcDate").value||null,tags:$("#srcTags").value,content:$("#srcContent").value};
  if(!b.title.trim()){toast("来源标题不能为空");return}const r=await jpost("/api/source/add",b);if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("来源 #"+r.id+(r.created?" 已新增":" 已更新"));$("#srcTitle").value="";$("#srcUrl").value="";$("#srcContent").value="";await loadSources();loadSpaces();
}
async function addEvidence(){
  const b={node:$("#evNode").value,source:$("#evSource").value,stance:$("#evStance").value,locator:$("#evLocator").value,weight:$("#evWeight").value||null,note:$("#evNote").value,quote:$("#evQuote").value};
  if(!b.node.trim()||!b.source.trim()||!b.quote.trim()){toast("node / source / quote 必填");return}const r=await jpost("/api/evidence/add",b);if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("证据 #"+r.id+(r.created?" 已绑定":" 已更新"));await loadSources();
}
async function addOutcome(){
  const b={node:$("#outNode").value.trim(),outcome:$("#outValue").value,horizon:$("#outHorizon").value||"1Y",evaluated_at:$("#outDate").value||null,return_pct:$("#outReturn").value||null,benchmark_return_pct:$("#outBench").value||null,alpha_pct:$("#outAlpha").value||null,max_drawdown_pct:$("#outDrawdown").value||null,catalyst_hit:($("#outCatalyst").value===""?null:($("#outCatalyst").value==="true")),note:$("#outNote").value||"",source_id:$("#outSource").value||null};
  if(!b.node){toast("node 不能为空");return}const r=await jpost("/api/outcome/add",b);if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("结果 #"+r.id+(r.created?" 已写入":" 已更新"));await loadOutcomes();loadSpaces();
}
async function addProject(){const p=$("#projPath").value.trim();if(!p){toast("请输入项目目录");return}const r=await jpost("/api/projects/add",{path:p,title:$("#projTitle").value||null});if(!r.ok){toast("失败："+(r.error||"unknown"));return}toast("已注册 "+r.project.title);$("#projPath").value="";await loadSpaces();loadSpacesPage()}
function globalSearch(){const q=$("#globalSearch").value.trim();if(!q)return;$("#mSearch").value=q;switchTab("memory");loadMemory()}
$$(".nav button").forEach(b=>b.onclick=()=>switchTab(b.dataset.tab));
$("#spaceSel").onchange=()=>{const sp=S.spaces.find(x=>x.key===$("#spaceSel").value);if(sp){setSpace(sp);switchTab(S.tab)}};
$("#refreshBtn").onclick=async()=>{await loadSpaces();switchTab(S.tab);toast("已刷新")};
$("#globalSearch").addEventListener("keydown",e=>{if(e.key==="Enter")globalSearch()});
$("#addBtn").onclick=openAdd;$("#cancelAdd").onclick=closeAdd;$("#addScrim").onclick=closeAdd;$("#saveAdd").onclick=saveAdd;
$("#mSearch").oninput=loadMemory;$("#mKind").onchange=loadMemory;$("#mStage").onchange=loadMemory;$("#mVerdict").onchange=loadMemory;
$("#gZoomIn").onclick=()=>{G.v.k=Math.min(6,G.v.k*1.25);render()};$("#gZoomOut").onclick=()=>{G.v.k=Math.max(.2,G.v.k*.8);render()};$("#gFit").onclick=()=>{fitGraph();render()};$("#gReheat").onclick=()=>{G.alpha=1};
$("#addSourceBtn").onclick=addSource;$("#addEvidenceBtn").onclick=addEvidence;$("#addProjectBtn").onclick=addProject;$("#addOutcomeBtn").onclick=addOutcome;
$("#gLimit").onchange=()=>loadGraph();
$("#drawerClose").onclick=closeDrawer;$("#drawerScrim").onclick=closeDrawer;
document.addEventListener("keydown",e=>{if(e.key==="Escape"){closeDrawer();closeAdd()}});
if(READONLY){$("#addBtn").style.display="none";$("#roBadge").style.display="inline-flex"}
(async()=>{await loadSpaces();await loadOverview()})();
</script>
</body></html>
"""
