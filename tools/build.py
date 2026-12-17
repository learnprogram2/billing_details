#!/usr/bin/env python3
"""Build spending summaries, GitBook Markdown pages, and local detail files.

Usage:
  python3 tools/build.py

How it works:
  1. Scans any local raw folders matching data/20* (git-ignored) and parses bills.
  2. Merges computed monthly aggregates into data/summary.json (tracked in Git,
     containing ONLY category/platform/funding totals — zero timestamps, item names,
     phone numbers, or card numbers). Historical months in summary.json are preserved
     even on a new computer that does not have older raw folders.
  3. Renders GitBook pages: README.md, SUMMARY.md, and my_bills/<YYYY-MM>.md.
  4. When local raw data is present, also writes data/transactions.csv (git-ignored).
"""
import calendar
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BILLS_DIR = ROOT / "my_bills"
SUMMARY_PATH = DATA_DIR / "summary.json"
RULES_PATH = DATA_DIR / "rules.json"

BUDGET = 4000.0
FIXED_CATS = ("社保", "住房", "车险", "黄金")

CAT_MAP = {
    "服饰鞋包": "服饰", "服饰装扮": "服饰",
    "超市日用": "日用百货", "家居日用": "日用百货", "家居家装": "日用百货", "日用百货": "日用百货",
    "文化休闲": "文娱", "文化娱乐": "文娱", "教育培训": "文娱",
    "数码订阅": "数码", "数码电器": "数码", "会员权益": "数码",
    "住房物业": "住房", "酒店旅游": "旅行住宿", "交通出行": "交通",
    "食品生鲜": "餐饮", "餐饮美食": "餐饮",
    "保险": "车险", "黄金珠宝": "黄金", "爱车养车": "养车", "运动户外": "运动户外",
}
PLAT_CAT = {
    "加油": "加油", "ETC/停车": "ETC停车", "车险": "车险",
    "房租/公寓": "住房", "社保": "社保", "转给个人": "转给个人",
    "出行": "交通", "途家": "旅行住宿",
}
SKIP_CAT = ("投资理财", "信用借还", "退款", "账户存取", "转账红包", "收入")


def load_rules():
    if RULES_PATH.exists():
        return json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return {"taobao_keywords": ["顺手公益", "慈善募捐", "外卖订单"], "rent_keywords": ["住房", "公寓"], "card_labels": {}, "monthly_notes": {}}


def build_plat_patterns(rules):
    tb_kws = rules.get("taobao_keywords") or ["外卖订单"]
    rent_kws = rules.get("rent_keywords") or ["住房"]
    return [
        (r"^美团|大众点评|美团App", "美团/点评"),
        (r"拼多多|^商户单号XP", "拼多多"),
        ("|".join(tb_kws), "淘宝"),
        (r"叮咚买菜", "叮咚买菜"),
        (r"^盒马", "盒马"),
        (r"途家", "途家"),
        (r"闲鱼", "闲鱼"),
        (r"社保|税务局", "社保"),
        ("|".join(rent_kws), "房租/公寓"),
        (r"^转账-转给", "转给个人"),
        (r"ETC|高速公路|停车", "ETC/停车"),
        (r"加油|汽油|燃油|石油|石化|海油|壳牌", "加油"),
        (r"高德打车|滴滴|青桔|哈啰|街兔|松果|地铁|公交|骑安|奇乘|特惠快车", "出行"),
        (r"保费|保险", "车险"),
        (r"iCloud|^Apple$", "Apple"),
    ]


def classify_platform(name, wallet, plat_patterns):
    for pat, label in plat_patterns:
        if pat and re.search(pat, name):
            return label
    return f"线下扫码·{wallet}"


def classify_category(name, plat, app_cat):
    if plat in PLAT_CAT:
        return PLAT_CAT[plat]
    if "黄金" in name:
        return "黄金"
    return CAT_MAP.get(app_cat, "其他")


def normalize_funding(f, card_labels):
    for code, clean_label in card_labels.items():
        if code in f:
            return clean_label
    for prefix, label in [
        ("支付宝小荷包", "支付宝小荷包"),
        ("微信", "微信"),
        ("Mastercard", "Mastercard 信用卡"),
        ("MasterCard", "MasterCard 外币卡"),
        ("中国银行储蓄卡", "中行储蓄卡"),
        ("京东·白条", "京东白条"),
        ("京东", "京东在线支付"),
        ("美团月付", "美团月付"),
        ("美团·支付宝", "支付宝·日常"),
        ("支付宝·卡", "支付宝·日常"),
        ("海外", "海外支付(淘宝)"),
        ("账户余额", "支付宝余额"),
    ]:
        if f.startswith(prefix):
            return label
    # Strip any residual parenthesized card digits for public safety
    return re.sub(r"\(\d{4}\)|\s+\d{4}$", "", f)


def read_nonempty_lines(path: Path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            yield line


def parse_folder(folder: Path, rules, plat_patterns):
    m = re.match(r"^(\d{4})", folder.name)
    if not m:
        return []
    year = int(m.group(1))
    rows = []

    def add(dt, name, amt, app_cat, wallet, fund_detail, plat=None):
        if amt <= 0:
            return
        plat = plat or classify_platform(name, wallet, plat_patterns)
        month = int(dt[:2])
        rows.append({
            "ym": f"{year}-{month:02d}",
            "year": year,
            "month": month,
            "date": f"{year}-{dt[:5]}",
            "dt": dt,
            "name": name,
            "amt": round(amt, 2),
            "plat": plat,
            "cat": classify_category(name, plat, app_cat),
            "wallet": wallet,
            "fund": normalize_funding(fund_detail, rules.get("card_labels", {})),
            "fund_detail": fund_detail,
        })

    paym = {}
    for l in read_nonempty_lines(folder / "alipay_paymethod.txt"):
        t, a, method = l.split("|")
        paym[(t, float(a))] = method

    for l in read_nonempty_lines(folder / "alipay_all_raw.txt"):
        rm = re.match(r"^(.*)，([+-]?)([\d,]+\.\d+)元，(.*?)，(.*?)，，(\d\d-\d\d \d\d:\d\d)$", l)
        if not rm:
            raise ValueError(f"Unrecognized Alipay line in {folder}: {l}")
        name, sign, amt_s, st, cat, t = rm.groups()
        amt = float(amt_s.replace(",", ""))
        if sign == "+" or cat.startswith(SKIP_CAT) or name.startswith("退款-") or "-退款-" in name:
            continue
        if "交易关闭" in st or "全额退款" in st:
            continue
        ref = re.search(r"已退款\(￥([\d.]+)\)", st)
        net = amt - (float(ref.group(1)) if ref else 0)
        cat = re.sub(r"(自动扣款成功|已完成|等待确认收货|已退款.*)$", "", cat)
        if sign == "-":
            fund = paym.get((t, amt), "支付宝·卡/花呗(未逐笔核)")
        else:
            fund = paym.get((t, amt), "支付宝小荷包")
            if not fund.startswith("支付宝小荷包"):
                fund = "支付宝小荷包"
        add(t, name, net, cat, "支付宝", fund)

    for l in read_nonempty_lines(folder / "wechat_raw.txt"):
        name, amt_s, cat, t, note = (l.split("|") + [""])[:5]
        if "全额退款" not in note:
            add(t, name, float(amt_s), cat, "微信", "微信(零钱/卡)")

    ali_mt = {(r["dt"][:5], r["amt"]) for r in rows if r["plat"] == "美团/点评"}
    for l in read_nonempty_lines(folder / "meituan_raw.txt"):
        name, amt_s, cat, t, note = l.split("|")
        if "全额退款" in note:
            continue
        amt = float(amt_s)
        if "美团月付" in note:
            add(t, name, amt, cat, "美团", "美团月付(信用)", "美团/点评")
        elif not any(d == t[:5] and abs(a - amt) < 1 for d, a in ali_mt):
            add(t, name, amt, cat, "美团", "美团·支付宝(支付宝账单无此笔)", "美团/点评")

    for l in read_nonempty_lines(folder / "pdd_duoduo_raw.txt"):
        name, amt_s, cat, t, note = l.split("|")
        if "全额退款" in note:
            continue
        ref = re.search(r"退款([\d.]+)", note)
        net = float(amt_s) - (float(ref.group(1)) if ref else 0)
        add(t, name, net, cat, "多多支付", "MasterCard 外币卡", "拼多多")

    for l in read_nonempty_lines(folder / "jd_raw.txt"):
        name, amt_s, cat, t, note = (l.split("|") + [""])[:5]
        add(t, name, float(amt_s), cat, "京东", note.replace("付款:", "京东·") if note else "京东", "京东")

    for l in read_nonempty_lines(folder / "overrides.txt"):
        old, new, cat, plat = l.split("|")
        for r in rows:
            if r["name"] == old:
                r.update(name=new, cat=cat, plat=plat)

    return rows


def summarize_month(ym, rows, note_override=""):
    year, month = map(int, ym.split("-"))
    days_in_month = calendar.monthrange(year, month)[1]
    max_day = max(int(r["date"][8:10]) for r in rows)
    is_partial = max_day <= 25

    by_cat = defaultdict(float)
    by_plat = defaultdict(float)
    by_fund = defaultdict(float)
    flows_fp = defaultdict(float)
    flows_pc = defaultdict(float)

    for r in rows:
        a = r["amt"]
        by_cat[r["cat"]] += a
        by_plat[r["plat"]] += a
        by_fund[r["fund"]] += a
        flows_fp[(r["fund"], r["plat"])] += a
        flows_pc[(r["plat"], r["cat"])] += a

    total = round(sum(r["amt"] for r in rows), 2)
    fixed = round(sum(by_cat[c] for c in FIXED_CATS if c in by_cat), 2)
    personal = round(total - fixed, 2)

    def sorted_dict(d):
        return {k: round(v, 2) for k, v in sorted(d.items(), key=lambda x: -x[1]) if round(v, 2) > 0}

    note = note_override
    if not note:
        daily_cats = [(k, v) for k, v in by_cat.items() if k not in FIXED_CATS]
        daily_cats.sort(key=lambda x: -x[1])
        top_str = f"{daily_cats[0][0]}（¥{daily_cats[0][1]:,.0f}）" if daily_cats else "日常消费"
        pct = personal / BUDGET * 100
        prefix = f"截至 {month} 月 {max_day} 日，" if is_partial else f"{month} 月"
        note = f"{prefix}个人开销 ¥{personal:,.2f}（占月预算 {pct:.1f}%），日常最大支出项为{top_str}。"

    return {
        "ym": ym,
        "year": year,
        "month": month,
        "days_in_month": days_in_month,
        "max_day": max_day,
        "is_partial": is_partial,
        "count": len(rows),
        "total": total,
        "fixed": fixed,
        "personal": personal,
        "budget": BUDGET,
        "note": note,
        "by_category": sorted_dict(by_cat),
        "by_platform": sorted_dict(by_plat),
        "by_funding": sorted_dict(by_fund),
        "flows_funding_platform": [
            {"source": s, "target": t, "amount": round(v, 2)}
            for (s, t), v in sorted(flows_fp.items(), key=lambda x: -x[1]) if round(v, 2) > 0
        ],
        "flows_platform_category": [
            {"source": s, "target": t, "amount": round(v, 2)}
            for (s, t), v in sorted(flows_pc.items(), key=lambda x: -x[1]) if round(v, 2) > 0
        ],
    }


def fmt(n):
    return f"¥{n:,.2f}"


def bar(ratio, width=10):
    filled = max(0, min(width, round(ratio * width)))
    return "█" * filled + "░" * (width - filled)


def render_month_md(m):
    ym = m["ym"]
    title_suffix = f"（截至 {m['max_day']} 日）" if m["is_partial"] else ""
    pct = m["personal"] / m["budget"] * 100 if m["budget"] else 0
    days_elapsed = m["max_day"] if m["is_partial"] else m["days_in_month"]
    status = (
        f"🟢 进度正常 ({pct:.1f}%)" if m["is_partial"] and pct <= (m["max_day"] / m["days_in_month"] * 100 + 10)
        else ("🟢 预算内" if pct <= 100 else f"🔴 超支 {fmt(m['personal'] - m['budget'])}")
    )
    fixed_parts = " · ".join(
        f"{c} {fmt(m['by_category'][c])}" for c in FIXED_CATS if m["by_category"].get(c, 0) > 0
    ) or "无"

    lines = [
        f"# {m['year']} 年 {m['month']} 月支出报告{title_suffix}",
        "",
        f"> 💡 **月度判断**：{m['note']}",
        "",
        "## 核心指标",
        "",
        "| 指标 | 金额 / 数值 | 说明 |",
        "| :--- | ---: | :--- |",
        f"| **消费总计** | **{fmt(m['total'])}** | 共 {m['count']} 笔 · 统计 {days_elapsed} 天（日均 {fmt(m['total'] / days_elapsed)}） |",
        f"| **个人开销（预算口径）** | **{fmt(m['personal'])}** | `{bar(pct / 100)}` {pct:.1f}% / 月预算 {fmt(m['budget'])} · {status} |",
        f"| **固定与专项支出** | **{fmt(m['fixed'])}** | {fixed_parts} |",
        f"| **日常日均开销** | **{fmt(m['personal'] / days_elapsed)}** | 剔除社保、住房、车险、黄金后的日均消费 |",
        "",
        "## 资金流向图（账户 → 平台 → 类目）",
        "",
        "```mermaid",
        "flowchart LR",
    ]

    node_ids = {}

    def nid(prefix, label):
        key = (prefix, label)
        if key not in node_ids:
            node_ids[key] = f"{prefix}{len(node_ids) + 1}"
        return node_ids[key]

    # Show top flows (>= 1% of month total or top 12 per stage) so diagram stays crisp
    min_flow = max(15.0, m["total"] * 0.01)
    fp_shown = [f for f in m["flows_funding_platform"] if f["amount"] >= min_flow][:12]
    pc_shown = [f for f in m["flows_platform_category"] if f["amount"] >= min_flow][:14]

    for f in fp_shown:
        s = nid("F", f["source"])
        t = nid("P", f["target"])
        lines.append(f'    {s}["{f["source"]}"] -->|"{fmt(f["amount"])}"| {t}["{f["target"]}"]')
    for f in pc_shown:
        s = nid("P", f["source"])
        t = nid("C", f["target"])
        lines.append(f'    {s}["{f["source"]}"] -->|"{fmt(f["amount"])}"| {t}["{f["target"]}"]')
    lines.extend(["```", ""])

    def add_table(heading, col_name, data_dict):
        lines.extend([
            f"## {heading}",
            "",
            f"| {col_name} | 金额 | 占比 | 分布 |",
            "| :--- | ---: | ---: | :--- |",
        ])
        for k, v in data_dict.items():
            r = v / m["total"] if m["total"] else 0
            tag = " *(专项)*" if k in FIXED_CATS and col_name == "类目" else ""
            lines.append(f"| **{k}**{tag} | {fmt(v)} | {r * 100:.1f}% | `{bar(r)}` |")
        lines.append("")

    add_table("消费类目明细", "类目", m["by_category"])
    add_table("消费平台分布", "平台", m["by_platform"])
    add_table("支付账户构成", "资金账户", m["by_funding"])
    return "\n".join(lines)


def render_readme_and_summary(months_data):
    ordered = [months_data[k] for k in sorted(months_data.keys(), reverse=True)]
    chron = list(reversed(ordered))

    tot_all = sum(m["total"] for m in ordered)
    fix_all = sum(m["fixed"] for m in ordered)
    per_all = sum(m["personal"] for m in ordered)
    cnt_all = sum(m["count"] for m in ordered)
    bud_all = sum(m["budget"] for m in ordered)

    cat_all = defaultdict(float)
    plat_all = defaultdict(float)
    for m in ordered:
        for k, v in m["by_category"].items():
            cat_all[k] += v
        for k, v in m["by_platform"].items():
            plat_all[k] += v

    span_str = f"{chron[0]['ym']} ~ {chron[-1]['ym']}" if chron else "暂无数据"
    lines = [
        "# 个人支出账本",
        "",
        f"记录个人每月真实消费结构与预算执行情况（统计区间：**{span_str}**，仅展示分类聚合数据，不含逐笔隐私流水）。",
        "",
        "> **统计口径**：每笔钱只在真正花出去时记一次（理财、存取转入、信用卡/花呗/月付还款及全额退款不计）。  ",
        "> **预算基准**：`个人开销 = 消费总计 − 社保 − 住房 − 车险 − 黄金`，每月预算 **¥4,000.00**。",
        "",
        "## 累计总览",
        "",
        "| 累计消费总计 | 累计个人开销（日常） | 累计固定与专项 | 累计记账笔数 |",
        "| :---: | :---: | :---: | :---: |",
        f"| **{fmt(tot_all)}** | **{fmt(per_all)}** *(总预算 {fmt(bud_all)})* | **{fmt(fix_all)}** | **{cnt_all} 笔** |",
        "",
        "## 各月支出与预算达成",
        "",
        "| 月份 | 消费总计 | 固定与专项 | 个人开销（预算 ¥4,000） | 预算进度 | 状态 |",
        "| :--- | ---: | ---: | ---: | :--- | :--- |",
    ]

    for m in ordered:
        ym = m["ym"]
        pct = m["personal"] / m["budget"] * 100 if m["budget"] else 0
        label = f"{ym} *(至{m['max_day']}日)*" if m["is_partial"] else ym
        if m["is_partial"]:
            st = f"🟢 进行中 ({pct:.0f}%)"
        elif pct <= 100:
            st = f"🟢 结余 {fmt(m['budget'] - m['personal'])}"
        else:
            st = f"🔴 超支 {fmt(m['personal'] - m['budget'])}"
        lines.append(
            f"| [{label}](my_bills/{ym}.md) | {fmt(m['total'])} | {fmt(m['fixed'])} | **{fmt(m['personal'])}** | `{bar(pct / 100)}` {pct:.1f}% | {st} |"
        )

    lines.extend([
        "",
        "## 累计类目占比",
        "",
        "| 类目 | 累计金额 | 占总消费比 | 分布 |",
        "| :--- | ---: | ---: | :--- |",
    ])
    for k, v in sorted(cat_all.items(), key=lambda x: -x[1]):
        r = v / tot_all if tot_all else 0
        tag = " *(专项)*" if k in FIXED_CATS else ""
        lines.append(f"| **{k}**{tag} | {fmt(v)} | {r * 100:.1f}% | `{bar(r)}` |")

    lines.extend([
        "",
        "## 月度一句话复盘",
        "",
    ])
    for m in ordered:
        lines.append(f"- **[{m['ym']}](my_bills/{m['ym']}.md)**：{m['note']}")
    lines.append("")

    (ROOT / "README.md").write_text("\n".join(lines), encoding="utf-8")

    # GitBook official SUMMARY.md
    sum_lines = [
        "# Table of contents",
        "",
        "* [支出总览](README.md)",
        "",
        "## 月度账单",
        "",
    ]
    for m in ordered:
        suffix = f"（至 {m['max_day']} 日）" if m["is_partial"] else ""
        sum_lines.append(f"* [{m['year']} 年 {m['month']} 月{suffix}](my_bills/{m['ym']}.md)")
    sum_lines.append("")
    (ROOT / "SUMMARY.md").write_text("\n".join(sum_lines), encoding="utf-8")


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BILLS_DIR.mkdir(parents=True, exist_ok=True)

    rules = load_rules()
    plat_patterns = build_plat_patterns(rules)

    # Load existing summary.json so historical months survive on a new computer
    summary = {"months": {}}
    if SUMMARY_PATH.exists():
        summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    all_local_rows = []
    by_ym = defaultdict(list)
    raw_folders = sorted(
        p for p in DATA_DIR.iterdir()
        if p.is_dir() and re.match(r"^\d{4}-", p.name)
    )
    for folder in raw_folders:
        f_rows = parse_folder(folder, rules, plat_patterns)
        for r in f_rows:
            by_ym[r["ym"]].append(r)
        all_local_rows.extend(f_rows)

    notes_map = rules.get("monthly_notes", {})
    for ym, m_rows in sorted(by_ym.items()):
        m_rows.sort(key=lambda r: (r["date"], r["dt"]))
        summary["months"][ym] = summarize_month(ym, m_rows, notes_map.get(ym, ""))

    # Sort months cleanly in summary.json
    summary["months"] = {k: summary["months"][k] for k in sorted(summary["months"].keys())}
    SUMMARY_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Write local git-ignored transactions.csv when raw folders exist
    if all_local_rows:
        all_local_rows.sort(key=lambda r: (r["date"], r["dt"]))
        csv_path = DATA_DIR / "transactions.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "month", "date", "funding", "funding_detail", "platform", "category", "item", "amount", "wallet", "kind"])
            for i, r in enumerate(all_local_rows, 1):
                w.writerow([i, r["month"], r["date"], r["fund"], r["fund_detail"], r["plat"], r["cat"], r["name"], r["amt"], r["wallet"], "消费"])
        print(f"Local CSV: {len(all_local_rows)} rows -> {csv_path}")

    # Render GitBook Markdown files for every month in summary.json
    for ym, m_data in summary["months"].items():
        (BILLS_DIR / f"{ym}.md").write_text(render_month_md(m_data), encoding="utf-8")

    render_readme_and_summary(summary["months"])
    print(f"Updated GitBook pages for {len(summary['months'])} months: {', '.join(summary['months'].keys())}")


if __name__ == "__main__":
    main()
