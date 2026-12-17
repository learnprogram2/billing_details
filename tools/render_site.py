#!/usr/bin/env python3
"""Render GitHub Pages static HTML ledger:
  - index.html: Clean, minimal numbered directory & personal summary (no marketing hero)
  - my_bills/<YYYY-MM>.html (+ all.html): Focused monthly dashboard with
      1) Core metrics + 本期判断
      2) 资金流向桑基图 (centerpiece)
      3) 类目 · 平台 · 支付账户构成
All rendered strictly from privacy-safe data/summary.json.
"""
import json
from pathlib import Path

INDEX_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>一鸣的支出账本</title>
<style>
:root {
  --bg: #f6f7f8;
  --card: #ffffff;
  --ink: #18221d;
  --muted: #64706a;
  --line: #e3e7e4;
  --green: #1f634b;
  --green-soft: #eaf3ef;
  --danger: #b43c34;
  --danger-soft: #fdf0ef;
  --amber: #9a6519;
  --amber-soft: #fef7ec;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  font-size: 15px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
a { color: inherit; text-decoration: none; }
.wrap {
  max-width: 880px;
  margin: 0 auto;
  padding: 40px 20px 72px;
}
.top-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 22px;
}
.top-head h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 750;
  letter-spacing: -0.3px;
}
.top-head p {
  margin: 5px 0 0;
  font-size: 13px;
  color: var(--muted);
}
.all-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  font-weight: 600;
  color: var(--green);
  background: var(--green-soft);
  padding: 7px 14px;
  border-radius: 8px;
  transition: opacity 0.15s ease;
}
.all-link:hover { opacity: 0.85; }

.summary-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 28px;
}
.s-box {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 14px 16px;
}
.s-box span {
  display: block;
  font-size: 12px;
  color: var(--muted);
}
.s-box strong {
  display: block;
  font-size: 21px;
  font-weight: 700;
  margin-top: 3px;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.4px;
}
.s-box small {
  display: block;
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 2px;
  font-variant-numeric: tabular-nums;
}

.list-title {
  font-size: 13px;
  font-weight: 700;
  color: var(--muted);
  margin: 0 0 12px;
  letter-spacing: 0.5px;
}
.month-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.m-item {
  display: grid;
  grid-template-columns: 38px 1fr auto;
  gap: 14px;
  align-items: center;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 11px;
  padding: 18px 20px;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, transform 0.12s ease;
}
.m-item:hover {
  border-color: #9ec0b0;
  box-shadow: 0 3px 12px rgba(24, 34, 29, 0.05);
  transform: translateY(-1px);
}
.m-num {
  width: 30px;
  height: 30px;
  border-radius: 7px;
  background: #eef2ef;
  color: var(--green);
  font-family: ui-monospace, monospace;
  font-size: 13.5px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.m-main h2 {
  margin: 0;
  font-size: 16.5px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.m-note {
  margin: 5px 0 0;
  font-size: 13px;
  color: var(--muted);
  line-height: 1.5;
}
.m-right {
  text-align: right;
  min-width: 175px;
  font-variant-numeric: tabular-nums;
}
.m-personal {
  font-size: 18px;
  font-weight: 750;
}
.m-total {
  font-size: 12px;
  color: var(--muted);
  margin-top: 2px;
}
.mini-track {
  height: 5px;
  width: 120px;
  background: #edf0ee;
  border-radius: 99px;
  overflow: hidden;
  margin: 7px 0 0 auto;
}
.mini-track i {
  display: block;
  height: 100%;
  border-radius: 99px;
}
.tag {
  display: inline-block;
  font-size: 11px;
  font-weight: 600;
  padding: 1px 8px;
  border-radius: 99px;
}
.tag-ok { background: var(--green-soft); color: var(--green); }
.tag-over { background: var(--danger-soft); color: var(--danger); }
.tag-prog { background: var(--amber-soft); color: var(--amber); }

footer {
  margin-top: 36px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 680px) {
  .summary-strip { grid-template-columns: 1fr 1fr; }
  .m-item { grid-template-columns: 32px 1fr; }
  .m-right { grid-column: 2; text-align: left; min-width: 0; margin-top: 4px; }
  .mini-track { margin: 6px 0 0 0; }
}
</style>
</head>
<body>
<div class="wrap">
  <div class="top-head">
    <div>
      <h1>一鸣的支出账本</h1>
      <p>个人日常开销 = 总消费 − (社保 + 住房 + 车险 + 黄金) · 月预算基准 ¥4,000</p>
    </div>
    <a class="all-link" href="my_bills/all.html">查看全期汇总桑基图 →</a>
  </div>

  <div class="summary-strip" id="summaryStrip"></div>

  <div class="list-title">月度汇总清单（点击进入当月资金流向桑基图与构成）</div>
  <div class="month-list" id="monthList"></div>

  <footer>
    <span>仅展示分类聚合数据，原始逐笔流水保存在本地</span>
    <span id="spanInfo"></span>
  </footer>
</div>

<script id="summaryData" type="application/json">__SUMMARY_JSON__</script>
<script>
const SUMMARY = JSON.parse(document.getElementById("summaryData").textContent);
const fmtNum = new Intl.NumberFormat("zh-CN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmt = n => "¥" + fmtNum.format(Number(n || 0));
const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const keys = Object.keys(SUMMARY.months).sort();
const ordered = [...keys].reverse().map(k => SUMMARY.months[k]);

let tot = 0, fix = 0, per = 0, cnt = 0, bud = 0;
ordered.forEach(m => { tot += m.total; fix += m.fixed; per += m.personal; cnt += m.count; bud += m.budget; });

document.getElementById("summaryStrip").innerHTML = `
  <div class="s-box">
    <span>累计总消费 (${ordered.length}期)</span>
    <strong>${fmt(tot)}</strong>
    <small>共 ${cnt} 笔记录</small>
  </div>
  <div class="s-box">
    <span>累计个人日常开销</span>
    <strong>${fmt(per)}</strong>
    <small>同期累计预算 ${fmt(bud)}</small>
  </div>
  <div class="s-box">
    <span>累计固定与专项</span>
    <strong>${fmt(fix)}</strong>
    <small>社保 · 住房 · 车险 · 黄金</small>
  </div>
  <div class="s-box">
    <span>期均日常开销</span>
    <strong>${fmt(ordered.length ? per / ordered.length : 0)}</strong>
    <small>对比月预算 ¥4,000.00</small>
  </div>
`;

document.getElementById("monthList").innerHTML = ordered.map((m, idx) => {
  const pct = m.budget ? (m.personal / m.budget * 100) : 0;
  const title = m.is_partial ? `${m.year} 年 ${m.month} 月（截至 ${m.max_day} 日）` : `${m.year} 年 ${m.month} 月`;
  let tagCls = "tag-ok", tagTxt = `预算内 ${pct.toFixed(0)}%`, barColor = "var(--green)";
  if (m.is_partial) {
    tagCls = "tag-prog"; tagTxt = `进行中 ${pct.toFixed(1)}%`; barColor = "var(--amber)";
  } else if (pct > 100) {
    tagCls = "tag-over"; tagTxt = `超预算 +${fmt(m.personal - m.budget)}`; barColor = "var(--danger)";
  } else {
    tagTxt = `结余 ${fmt(m.budget - m.personal)}`;
  }

  return `
    <a class="m-item" href="my_bills/${m.ym}.html">
      <div class="m-num">${idx + 1}</div>
      <div class="m-main">
        <h2>
          <span>${esc(title)}</span>
          <span class="tag ${tagCls}">${esc(tagTxt)}</span>
        </h2>
        <p class="m-note">${esc(m.note)}</p>
      </div>
      <div class="m-right">
        <div class="m-personal">${fmt(m.personal)}</div>
        <div class="m-total">日常开销 · 总计 ${fmt(m.total)}</div>
        <div class="mini-track"><i style="width:${Math.min(100, pct).toFixed(1)}%;background:${barColor}"></i></div>
      </div>
    </a>
  `;
}).join("");

if (keys.length) {
  document.getElementById("spanInfo").textContent = `记录区间：${keys[0]} ~ ${keys[keys.length - 1]}`;
}
</script>
</body>
</html>
"""

DETAIL_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__PAGE_TITLE__</title>
<style>
:root {
  --bg: #f6f7f8;
  --card: #ffffff;
  --ink: #18221d;
  --muted: #64706a;
  --line: #e3e7e4;
  --green: #1f634b;
  --green-soft: #eaf3ef;
  --danger: #b43c34;
  --danger-soft: #fdf0ef;
  --amber: #9a6519;
  --amber-soft: #fef7ec;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  font-size: 14.5px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
a { color: inherit; text-decoration: none; }
button { font: inherit; cursor: pointer; }
.wrap {
  max-width: 1180px;
  margin: 0 auto;
  padding: 24px 20px 60px;
}

.topbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}
.left-nav {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 600;
  color: var(--green);
  background: var(--card);
  border: 1px solid var(--line);
  padding: 6px 12px;
  border-radius: 8px;
}
.back-btn:hover { background: var(--green-soft); border-color: #bdd6cb; }
.page-title {
  margin: 0;
  font-size: 21px;
  font-weight: 750;
  letter-spacing: -0.3px;
}
.switcher {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.sw-link {
  font-size: 12.5px;
  font-weight: 600;
  padding: 5px 11px;
  border-radius: 7px;
  color: var(--muted);
  background: var(--card);
  border: 1px solid var(--line);
  font-variant-numeric: tabular-nums;
}
.sw-link:hover { color: var(--ink); border-color: #c5cec9; }
.sw-link.active {
  background: var(--green);
  color: #fff;
  border-color: var(--green);
}

.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}
.card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 11px;
  padding: 16px 18px;
}
.k-label {
  font-size: 12px;
  color: var(--muted);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.k-val {
  font-size: 24px;
  font-weight: 750;
  margin: 4px 0 3px;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.5px;
}
.k-sub {
  font-size: 12px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.k-bar {
  height: 6px;
  background: #edf0ee;
  border-radius: 99px;
  overflow: hidden;
  margin-top: 7px;
}
.k-bar i { display: block; height: 100%; border-radius: 99px; }
.tag {
  font-size: 11px;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 99px;
}
.tag-ok { background: var(--green-soft); color: var(--green); }
.tag-over { background: var(--danger-soft); color: var(--danger); }
.tag-prog { background: var(--amber-soft); color: var(--amber); }

.judgment {
  background: #edf3ef;
  border-left: 3.5px solid var(--green);
  padding: 13px 18px;
  border-radius: 0 10px 10px 0;
  margin-bottom: 16px;
  font-size: 14px;
}
.judgment strong { color: var(--green); }
.judgment .fixed-detail {
  display: block;
  font-size: 12px;
  color: var(--muted);
  margin-top: 3px;
}

.sankey-panel {
  padding: 20px 22px;
  margin-bottom: 16px;
}
.panel-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}
.panel-head h2 {
  margin: 0;
  font-size: 16.5px;
  font-weight: 700;
}
.panel-head .sub {
  font-size: 12px;
  color: var(--muted);
  margin-left: 8px;
  font-weight: 400;
}
.toggle-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink);
  background: #f1f4f2;
  padding: 5px 12px;
  border-radius: 7px;
  border: 1px solid var(--line);
  user-select: none;
}
.sankey-wrap { width: 100%; overflow-x: auto; }
#sankeySvg { display: block; width: 100%; min-width: 780px; height: auto; }
.sankey-link {
  fill: none;
  stroke-opacity: 0.30;
  transition: stroke-opacity 0.15s ease;
  cursor: pointer;
}
.sankey-link.dimmed { stroke-opacity: 0.05; }
.sankey-link.highlight { stroke-opacity: 0.72; }
.sankey-node rect { rx: 2.5; cursor: pointer; transition: opacity 0.15s ease; }
.sankey-node.dimmed rect, .sankey-node.dimmed text { opacity: 0.22; }
.sankey-node text {
  font-size: 12px;
  fill: var(--ink);
  pointer-events: none;
  font-variant-numeric: tabular-nums;
}
.sankey-col-title {
  font-size: 11.5px;
  font-weight: 700;
  fill: var(--muted);
  letter-spacing: 0.8px;
}

.three-col {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}
.col-title {
  margin: 0 0 14px;
  font-size: 15px;
  font-weight: 700;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.col-title small { font-size: 11.5px; color: var(--muted); font-weight: 500; }
.bar-row { margin-bottom: 11px; }
.bar-row:last-child { margin-bottom: 0; }
.bar-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 13px;
  margin-bottom: 4px;
  gap: 8px;
}
.bar-top strong { font-variant-numeric: tabular-nums; font-size: 13px; }
.bar-top small { color: var(--muted); font-size: 11px; margin-left: 4px; font-weight: 400; }
.track {
  height: 6.5px;
  border-radius: 3px;
  background: #edf0ee;
  overflow: hidden;
}
.track i {
  display: block;
  height: 100%;
  background: #2b7a5e;
  border-radius: 3px;
}
.track i.fixed-bar { background: #8c9c92; }

footer {
  margin-top: 26px;
  font-size: 12px;
  color: var(--muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

#tooltip {
  position: fixed;
  pointer-events: none;
  background: rgba(20, 32, 26, 0.95);
  color: #f4f7f5;
  padding: 8px 12px;
  border-radius: 7px;
  font-size: 12px;
  line-height: 1.45;
  box-shadow: 0 6px 18px rgba(0,0,0,0.18);
  z-index: 1000;
  display: none;
  font-variant-numeric: tabular-nums;
}

@media (max-width: 900px) {
  .kpi-row { grid-template-columns: 1fr 1fr; }
  .three-col { grid-template-columns: 1fr; }
}
@media (max-width: 520px) {
  .kpi-row { grid-template-columns: 1fr; }
}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div class="left-nav">
      <a class="back-btn" href="../index.html">← 账单目录</a>
      <h1 class="page-title" id="pageHeading"></h1>
    </div>
    <div class="switcher" id="monthSwitcher"></div>
  </div>

  <div class="kpi-row" id="kpiRow"></div>

  <div class="judgment" id="judgmentBox"></div>

  <div class="card sankey-panel">
    <div class="panel-head">
      <h2>资金流向桑基图 <span class="sub">支付账户 → 消费平台 → 消费类目（悬停节点或流向查看明细占比）</span></h2>
      <label class="toggle-label">
        <input type="checkbox" id="excludeFixedToggle">
        <span>剔除固定与大宗专项（仅看日常开销）</span>
      </label>
    </div>
    <div class="sankey-wrap">
      <svg id="sankeySvg" viewBox="0 0 1120 520"></svg>
    </div>
  </div>

  <div class="three-col">
    <div class="card">
      <h3 class="col-title"><span>消费类目构成</span><small>Category</small></h3>
      <div id="catList"></div>
    </div>
    <div class="card">
      <h3 class="col-title"><span>消费平台构成</span><small>Platform</small></h3>
      <div id="platList"></div>
    </div>
    <div class="card">
      <h3 class="col-title"><span>支付账户构成</span><small>Funding</small></h3>
      <div id="fundList"></div>
    </div>
  </div>

  <footer>
    <span>预算口径：个人日常开销 = 消费总计 − (社保 + 住房 + 车险 + 黄金) · 月预算 ¥4,000.00</span>
    <span>仅展示分类聚合数据 · 原始逐笔流水保存在本地</span>
  </footer>
</div>

<div id="tooltip"></div>

<script id="summaryData" type="application/json">__SUMMARY_JSON__</script>
<script>
const SUMMARY = JSON.parse(document.getElementById("summaryData").textContent);
const VIEW = "__INITIAL_VIEW__";
const FIXED_CATS = new Set(["社保", "住房", "车险", "黄金"]);

const PAL_FUND = ["#1f634b", "#2563eb", "#0d9488", "#4f46e5", "#0284c7", "#64748b", "#7c3aed", "#b45309"];
const PAL_PLAT = ["#059669", "#d97706", "#2563eb", "#db2777", "#0891b2", "#ea580c", "#4f46e5", "#65a30d", "#475569"];
const PAL_CAT  = ["#1f634b", "#2563eb", "#ea580c", "#7c3aed", "#0891b2", "#d97706", "#db2777", "#16a34a", "#64748b"];

const fmtNum = new Intl.NumberFormat("zh-CN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmt = n => "¥" + fmtNum.format(Number(n || 0));
const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const monthKeys = Object.keys(SUMMARY.months).sort();
let excludeFixed = false;

function getViewData(view) {
  if (view !== "all" && SUMMARY.months[view]) return SUMMARY.months[view];
  const ms = monthKeys.map(k => SUMMARY.months[k]);
  let count = 0, total = 0, fixed = 0, personal = 0, budget = 0, days = 0;
  const by_category = {}, by_platform = {}, by_funding = {};
  const flowMap = new Map();
  for (const m of ms) {
    count += m.count; total += m.total; fixed += m.fixed; personal += m.personal; budget += m.budget;
    days += m.is_partial ? m.max_day : m.days_in_month;
    for (const [k, v] of Object.entries(m.by_category)) by_category[k] = (by_category[k] || 0) + v;
    for (const [k, v] of Object.entries(m.by_platform)) by_platform[k] = (by_platform[k] || 0) + v;
    for (const [k, v] of Object.entries(m.by_funding)) by_funding[k] = (by_funding[k] || 0) + v;
    for (const fl of m.flows) {
      const key = `${fl.funding}\x00${fl.platform}\x00${fl.category}`;
      flowMap.set(key, (flowMap.get(key) || 0) + fl.amount);
    }
  }
  const sortObj = obj => Object.fromEntries(Object.entries(obj).sort((a, b) => b[1] - a[1]));
  const flows = [...flowMap.entries()].map(([k, amount]) => {
    const [funding, platform, category] = k.split("\x00");
    return { funding, platform, category, amount };
  });
  return {
    ym: "all", is_all: true,
    span: `${monthKeys[0]} ~ ${monthKeys[monthKeys.length - 1]}`,
    month_count: ms.length, days_elapsed: days,
    count, total, fixed, personal, budget,
    note: `累计 ${ms.length} 期（${monthKeys[0]} 至 ${monthKeys[monthKeys.length - 1]}，共 ${days} 天、${count} 笔）：总消费 ${fmt(total)}，固定与专项合计 ${fmt(fixed)}，个人日常开销合计 ${fmt(personal)}（同期累计预算基准 ${fmt(budget)}）。`,
    by_category: sortObj(by_category),
    by_platform: sortObj(by_platform),
    by_funding: sortObj(by_funding),
    flows
  };
}

const D = getViewData(VIEW);

// Switcher & Heading
document.getElementById("pageHeading").textContent = D.is_all
  ? `全期汇总看板（${D.span}）`
  : `${D.year} 年 ${D.month} 月账单${D.is_partial ? `（截至 ${D.max_day} 日）` : ""}`;

const swHtml = [`<a class="sw-link ${VIEW === 'all' ? 'active' : ''}" href="all.html">全期汇总</a>`]
  .concat([...monthKeys].reverse().map(k => {
    const m = SUMMARY.months[k];
    const lbl = m.is_partial ? `${k} (至${m.max_day}日)` : k;
    return `<a class="sw-link ${VIEW === k ? 'active' : ''}" href="${k}.html">${esc(lbl)}</a>`;
  })).join("");
document.getElementById("monthSwitcher").innerHTML = swHtml;

// KPIs & Judgment
const days = D.is_all ? D.days_elapsed : (D.is_partial ? D.max_day : D.days_in_month);
const pct = D.budget ? (D.personal / D.budget * 100) : 0;
let tagCls = "tag-ok", tagTxt = `${pct.toFixed(1)}%`, barColor = "var(--green)";
if (D.is_partial) { tagCls = "tag-prog"; tagTxt = `进行中 ${pct.toFixed(1)}%`; barColor = "var(--amber)"; }
else if (pct > 100) { tagCls = "tag-over"; tagTxt = `超支 +${fmt(D.personal - D.budget)}`; barColor = "var(--danger)"; }
else { tagTxt = `预算内 (${pct.toFixed(1)}%)`; }

const fixedParts = ["社保", "住房", "车险", "黄金"]
  .filter(c => (D.by_category[c] || 0) > 0)
  .map(c => `${c} ${fmt(D.by_category[c])}`)
  .join(" · ") || "无固定/专项支出";

document.getElementById("kpiRow").innerHTML = `
  <div class="card">
    <div class="k-label"><span>消费总计</span><span>${D.count} 笔</span></div>
    <div class="k-val">${fmt(D.total)}</div>
    <div class="k-sub">统计 ${days} 天 · 全口径日均 ${fmt(days ? D.total / days : 0)}</div>
  </div>
  <div class="card">
    <div class="k-label"><span>个人日常开销</span><span class="tag ${tagCls}">${esc(tagTxt)}</span></div>
    <div class="k-val">${fmt(D.personal)}</div>
    <div class="k-sub">预算基准 ${fmt(D.budget)}</div>
    <div class="k-bar"><i style="width:${Math.min(100, pct).toFixed(1)}%;background:${barColor}"></i></div>
  </div>
  <div class="card">
    <div class="k-label"><span>固定与大宗专项</span><span>占 ${D.total ? (D.fixed / D.total * 100).toFixed(1) : 0}%</span></div>
    <div class="k-val">${fmt(D.fixed)}</div>
    <div class="k-sub">${esc(fixedParts)}</div>
  </div>
  <div class="card">
    <div class="k-label"><span>日常日均开销</span><span>剔除专项后</span></div>
    <div class="k-val">${fmt(days ? D.personal / days : 0)}</div>
    <div class="k-sub">参考日均预算线 ¥133.33 / 天</div>
  </div>
`;

document.getElementById("judgmentBox").innerHTML = `
  <strong>本期判断：</strong>${esc(D.note)}
  <span class="fixed-detail">固定与专项明细：${esc(fixedParts)}</span>
`;

function renderSankey() {
  const svg = document.getElementById("sankeySvg");
  const flows = excludeFixed ? D.flows.filter(f => !FIXED_CATS.has(f.category)) : D.flows;
  const sumAll = flows.reduce((s, f) => s + f.amount, 0);
  if (!flows.length || sumAll <= 0) {
    svg.innerHTML = `<text x="560" y="260" text-anchor="middle" fill="#64706a" font-size="14">当前筛选下暂无流向数据</text>`;
    return;
  }

  const W = 1120, H = 520;
  const padTop = 34, padBottom = 16, padLeft = 180, padRight = 180;
  const nodeW = 16, nodeGap = 9;
  const availH = H - padTop - padBottom;

  function buildLayer(field, palette) {
    const map = new Map();
    for (const f of flows) map.set(f[field], (map.get(f[field]) || 0) + f.amount);
    const sorted = [...map.entries()].sort((a, b) => b[1] - a[1]);
    const totalGap = Math.max(0, (sorted.length - 1) * nodeGap);
    const scale = (availH - totalGap) / sumAll;
    let y = padTop;
    const nodes = sorted.map(([name, val], i) => {
      const h = Math.max(3, val * scale);
      const nd = { field, name, val, y, h, color: palette[i % palette.length], inOff: 0, outOff: 0 };
      y += h + nodeGap;
      return nd;
    });
    const used = (y - nodeGap) - padTop;
    if (used > availH && nodes.length > 1) {
      const ratio = availH / used;
      let ny = padTop;
      for (const nd of nodes) {
        nd.h = Math.max(2.5, nd.h * ratio);
        nd.y = ny;
        ny += nd.h + nodeGap * ratio;
      }
    }
    return new Map(nodes.map(n => [n.name, n]));
  }

  const col0 = buildLayer("funding", PAL_FUND);
  const col1 = buildLayer("platform", PAL_PLAT);
  const col2 = buildLayer("category", PAL_CAT);
  const x0 = padLeft, x1 = Math.round(W / 2 - nodeW / 2), x2 = W - padRight - nodeW;

  function makeLinks(srcField, dstField, srcMap, dstMap, sx, dx, stage) {
    const pair = new Map();
    for (const f of flows) {
      const k = f[srcField] + "\x00" + f[dstField];
      pair.set(k, (pair.get(k) || 0) + f.amount);
    }
    const list = [...pair.entries()].map(([k, val]) => {
      const [sn, dn] = k.split("\x00");
      return { s: srcMap.get(sn), d: dstMap.get(dn), val, stage };
    }).sort((a, b) => (a.s.y - b.s.y) || (a.d.y - b.d.y));

    return list.map(p => {
      const sh = (p.val / p.s.val) * p.s.h;
      const dh = (p.val / p.d.val) * p.d.h;
      const sy = p.s.y + p.s.outOff + sh / 2;
      const dy = p.d.y + p.d.inOff + dh / 2;
      p.s.outOff += sh;
      p.d.inOff += dh;
      const thick = Math.max(1.3, (sh + dh) / 2);
      const mx = (sx + nodeW + dx) / 2;
      const path = `M ${sx + nodeW} ${sy.toFixed(2)} C ${mx.toFixed(2)} ${sy.toFixed(2)}, ${mx.toFixed(2)} ${dy.toFixed(2)}, ${dx} ${dy.toFixed(2)}`;
      return { ...p, thick, path, color: p.s.color };
    });
  }

  const allLinks = [
    ...makeLinks("funding", "platform", col0, col1, x0, x1, 0),
    ...makeLinks("platform", "category", col1, col2, x1, x2, 1)
  ];

  let out = `
    <text class="sankey-col-title" x="${x0 + nodeW}" y="18" text-anchor="end">支付账户</text>
    <text class="sankey-col-title" x="${x1 + nodeW / 2}" y="18" text-anchor="middle">消费平台</text>
    <text class="sankey-col-title" x="${x2}" y="18" text-anchor="start">消费类目</text>
    <g>
  `;
  allLinks.forEach((l, i) => {
    const p = (l.val / sumAll * 100).toFixed(1);
    out += `<path class="sankey-link" data-i="${i}" data-tip="${esc(l.s.name)} → ${esc(l.d.name)}<br><strong>${fmt(l.val)}</strong> (${p}%)" d="${l.path}" stroke="${l.color}" stroke-width="${l.thick.toFixed(2)}" />`;
  });
  out += `</g><g>`;

  function drawCol(map, x, pos) {
    for (const nd of map.values()) {
      const p = (nd.val / sumAll * 100).toFixed(1);
      const tx = pos === "left" ? x - 9 : x + nodeW + 8;
      const anchor = pos === "left" ? "end" : "start";
      const ty = nd.y + nd.h / 2 + 4;
      const show = nd.h >= 11 || map.size <= 14;
      out += `
        <g class="sankey-node" data-field="${nd.field}" data-name="${esc(nd.name)}" data-tip="${esc(nd.name)}<br><strong>${fmt(nd.val)}</strong> (占比 ${p}%)">
          <rect x="${x}" y="${nd.y.toFixed(2)}" width="${nodeW}" height="${nd.h.toFixed(2)}" fill="${nd.color}" />
          ${show ? `<text x="${tx}" y="${ty.toFixed(2)}" text-anchor="${anchor}">${esc(nd.name)} · ${fmt(nd.val)}</text>` : ""}
        </g>
      `;
    }
  }
  drawCol(col0, x0, "left");
  drawCol(col1, x1, "mid");
  drawCol(col2, x2, "right");
  out += `</g>`;
  svg.innerHTML = out;

  const tip = document.getElementById("tooltip");
  const showTip = (e, html) => { tip.innerHTML = html; tip.style.display = "block"; moveTip(e); };
  const moveTip = e => {
    tip.style.left = Math.min(window.innerWidth - 260, e.clientX + 14) + "px";
    tip.style.top = Math.max(12, e.clientY - 18) + "px";
  };
  const hideTip = () => { tip.style.display = "none"; };

  const linkEls = svg.querySelectorAll(".sankey-link");
  const nodeEls = svg.querySelectorAll(".sankey-node");

  nodeEls.forEach(nd => {
    const field = nd.dataset.field, name = nd.dataset.name;
    nd.addEventListener("mouseenter", e => {
      showTip(e, nd.dataset.tip);
      const fSet = new Set(), pSet = new Set(), cSet = new Set();
      flows.forEach(fl => {
        if (fl[field] === name) { fSet.add(fl.funding); pSet.add(fl.platform); cSet.add(fl.category); }
      });
      linkEls.forEach((el, idx) => {
        const l = allLinks[idx];
        const hit = field === "funding"
          ? (l.stage === 0 ? l.s.name === name : flows.some(fl => fl.funding === name && fl.platform === l.s.name && fl.category === l.d.name))
          : (field === "platform"
            ? (l.stage === 0 ? l.d.name === name : l.s.name === name)
            : (l.stage === 1 ? l.d.name === name : flows.some(fl => fl.category === name && fl.funding === l.s.name && fl.platform === l.d.name)));
        el.classList.toggle("highlight", hit);
        el.classList.toggle("dimmed", !hit);
      });
      nodeEls.forEach(o => {
        const ok = (o.dataset.field === "funding" && fSet.has(o.dataset.name)) ||
                   (o.dataset.field === "platform" && pSet.has(o.dataset.name)) ||
                   (o.dataset.field === "category" && cSet.has(o.dataset.name));
        o.classList.toggle("dimmed", !ok);
      });
    });
    nd.addEventListener("mousemove", moveTip);
    nd.addEventListener("mouseleave", () => {
      hideTip();
      linkEls.forEach(el => el.classList.remove("highlight", "dimmed"));
      nodeEls.forEach(el => el.classList.remove("dimmed"));
    });
  });

  linkEls.forEach(el => {
    el.addEventListener("mouseenter", e => {
      showTip(e, el.dataset.tip);
      linkEls.forEach(o => { o.classList.toggle("highlight", o === el); o.classList.toggle("dimmed", o !== el); });
    });
    el.addEventListener("mousemove", moveTip);
    el.addEventListener("mouseleave", () => {
      hideTip();
      linkEls.forEach(o => o.classList.remove("highlight", "dimmed"));
    });
  });
}

function renderBreakdown(id, obj, total, markFixed) {
  const entries = Object.entries(obj);
  const maxVal = entries.length ? entries[0][1] : 1;
  document.getElementById(id).innerHTML = entries.map(([k, v]) => {
    const p = total ? (v / total * 100).toFixed(1) : "0.0";
    const w = Math.max(1.5, (v / maxVal * 100)).toFixed(1);
    const isFix = markFixed && FIXED_CATS.has(k);
    return `
      <div class="bar-row">
        <div class="bar-top">
          <span>${esc(k)}${isFix ? '<small>(专项)</small>' : ''}</span>
          <strong>${fmt(v)}<small>${p}%</small></strong>
        </div>
        <div class="track"><i class="${isFix ? 'fixed-bar' : ''}" style="width:${w}%"></i></div>
      </div>
    `;
  }).join("");
}

document.getElementById("excludeFixedToggle").addEventListener("change", e => {
  excludeFixed = e.target.checked;
  renderSankey();
});

renderSankey();
renderBreakdown("catList", D.by_category, D.total, true);
renderBreakdown("platList", D.by_platform, D.total, false);
renderBreakdown("fundList", D.by_funding, D.total, false);
</script>
</body>
</html>
"""


def render_all(root: Path, summary: dict):
    summary_json = json.dumps(summary, ensure_ascii=False, separators=(",", ":"))

    # 1. Clean 1-2-3-4 directory index.html
    index_html = INDEX_TEMPLATE.replace("__SUMMARY_JSON__", summary_json)
    (root / "index.html").write_text(index_html, encoding="utf-8")

    # 2. Per-month dashboards + all.html inside my_bills/
    bills_dir = root / "my_bills"
    bills_dir.mkdir(parents=True, exist_ok=True)

    all_html = (
        DETAIL_TEMPLATE
        .replace("__PAGE_TITLE__", "全期汇总看板 · 一鸣的支出账本")
        .replace("__SUMMARY_JSON__", summary_json)
        .replace("__INITIAL_VIEW__", "all")
    )
    (bills_dir / "all.html").write_text(all_html, encoding="utf-8")

    for ym, m in summary["months"].items():
        sub_html = (
            DETAIL_TEMPLATE
            .replace("__PAGE_TITLE__", f"{m['year']}年{m['month']}月账单 · 一鸣的支出账本")
            .replace("__SUMMARY_JSON__", summary_json)
            .replace("__INITIAL_VIEW__", ym)
        )
        (bills_dir / f"{ym}.html").write_text(sub_html, encoding="utf-8")
