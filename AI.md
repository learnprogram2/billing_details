# AI 记账工作流

用 Pinky 读取 iPhone 上 6 个 App 的账单，原始流水只存本地 `data/<YYYY-MM>/`（Git 忽略），再运行脚本更新公开的月度汇总与 GitHub Pages 静态网页。

## 1. 算账口径

- **只记一次**：每笔钱只在真正花出去时记一次。
- **不算消费**：转入小荷包、小荷包互转、余额宝与理财、花呗/白条/美团月付还款、收款、红包、单独的退款行。
- **退款处理**：全额退款和交易关闭不记；部分退款按扣掉退款后的净额记。
- **支付宝小荷包**：支付宝账单里没有 `+`/`-` 号的金额是小荷包付款，算消费（不能只筛“支出”，否则会漏）。
- **跨 App 去重**：走支付宝付的美团、淘宝、拼多多以支付宝账单为准；额外只补三块：**美团月付订单**、**拼多多多多支付**、**京东订单**。
- **特殊项**：社保、房租、转给个人算消费；二手物品按买入价算，卖掉回血不抵扣。
- **预算线**：`个人开销 = 消费总计 − 社保 − 住房 − 车险 − 黄金`，每月预算 **4,000 元**。

## 2. 连手机抄账（Pinky）

通用规矩：
- `phone_connect` 必须带 `connection: "helper"`（防支付宝、微信检测到屏幕共享自动退出）。
- **严格只读**：严禁点付款、转账、还款、下单。遇到面容解锁或滑块验证，调 `phone_handoff` 交给本人操作。
- **长列表**：用 `phone_read_list`（带 `continuation` 续读并去重）。
- **卡顿兜底**：若提示元素树太慢（`too slow`），用 `phone_observe { save: "x.png" }` 截图落盘（不要传原图进会话），再用本地 OCR 识字（编译：`swiftc -O tools/ocr.swift -o tools/ocr`，截图在 `~/Library/Application Support/Pinky/files/<设备ID>/`）。
- **对账铁律**：每读完一个 App，必须把算出的当月收支合计与 App 页头显示的数字核对一致。

各 App 入口与落盘格式（存放在 `data/<YYYY-MM>/`）：

| App | 入口与操作要点 | 文件名与每行格式 |
| :--- | :--- | :--- |
| **支付宝** | 我的 → 账单（选“全部”，读完当月）。大额消费（如 ≥150 元）在筛选里设最低金额后逐笔点开看付款方式 | `alipay_all_raw.txt`：`名称，金额元，状态，类目状态，，MM-DD HH:MM`<br>`alipay_paymethod.txt`：`MM-DD HH:MM\|金额\|付款方式` |
| **微信** | 我 → 服务 → 钱包 → 账单。列表下新上旧，`read_list` 用 `direction: "up"`、`scroll_percent: 35` | `wechat_raw.txt`：`名称\|金额\|类目\|MM-DD HH:MM\|备注`（全额退款写进备注） |
| **美团** | 我的 → 钱包 → 账单。快滑翻不动，必须用 `duration_ms: 1200` 慢滑，记下每笔付款方式 | `meituan_raw.txt`：`名称\|金额\|类目\|MM-DD HH:MM\|付款:美团月付或支付宝;全额退款` |
| **拼多多** | 个人中心 → 多多钱包 → 交易记录（只抄多多支付银行卡扣款项；走支付宝/微信的已在那边账单里） | `pdd_duoduo_raw.txt`：`商品\|金额\|类目\|MM-DD HH:MM\|退款x;付款:卡;订单+手续费` |
| **京东** | 我的 → 全部订单，逐单看下单时间与支付方式（银行卡/白条/在线） | `jd_raw.txt`：`商品\|金额\|类目\|MM-DD HH:MM\|付款:方式` |
| **淘宝** | 我的淘宝 → 全部订单。淘宝的钱已在支付宝里，这一步只为认出支付宝里哪些商品名属于淘宝 | `taobao_raw.txt`；把新商品名关键词加进本地 `data/rules.json` 的 `taobao_keywords` |

手工修正单笔名称或分类写在 `data/<YYYY-MM>/overrides.txt`：`原名称|新名称|类目|平台`。  
当月一句话点评写在本地 `data/rules.json` 的 `monthly_notes` 里。

## 3. 生成与发布

1. 运行构建脚本：
   ```bash
   python3 tools/build.py
   ```
   脚本会自动扫描本地 `data/20*` 原始账单，与已有的 `data/summary.json` 合并（换新电脑后即使没有旧月份原始流水，历史月份汇总也不会丢），并自动刷新：
   - `data/summary.json`（仅含月度分类/平台/账户汇总，无任何时间与商品名隐私）
   - `index.html`、`my_bills/<YYYY-MM>.html`、`README.md`（GitHub Pages 静态网页与归档页）
   - `data/transactions.csv`（本地全量逐笔明细，Git 自动忽略）
2. 提交前执行 `git status` 与 `git diff` 检查，确认**没有任何逐笔流水、具体时间、商品名、人名或手机号**进入版本库，然后 `git commit` 并推送即可，GitHub Pages 会自动更新线上页面。
