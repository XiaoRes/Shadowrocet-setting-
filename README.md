# Shadowrocket 個人精簡配置與模組集

精簡、低耗電、免維護的 iOS **Shadowrocket** 基礎主配置與 `.sgmodule` 模組集合。全部檔案皆使用內建策略（`DIRECT` / `PROXY` / `REJECT*`），不含任何個人節點或憑證，並透過自動化腳本驗證語法、MITM 安全與 302 防迴圈。

---

## 一、乾淨基礎主配置（中國大陸／深圳網路環境優化・一鍵匯入）

針對**中國大陸（如深圳）本地網路＋代理節點**調校的乾淨主配置，已內建低延遲國內 DNS、免污染海外規則、Telegram IP 直連修正、國內 `GEOIP,CN` 自動直連，以及 `always-reject-url-rewrite = true`、`ipv6 = false`、`h2 = true`：

- **主配置 Raw 連結（`base-personal.conf`）**：
  ```text
  https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/configs/base-personal.conf
  ```
- **匯入步驟**：打開 Shadowrocket → 底部 **配置（資料夾圖示）** → 右上角 **+** → 貼上上方網址點 **下載** → 點剛下載的 `base-personal.conf` → 選 **使用配置**。
- **分流邏輯**：
  - **零污染直走代理（`PROXY`）**：AI 服務（模組 04）、Google／YouTube、X／Reddit／IG／FB／Threads、Telegram（含原生 App IP 段）、WhatsApp／Discord／LINE、台灣論壇與 `.tw`（Dcard／PTT／巴哈）、Netflix／Spotify 等，皆排在 `GEOIP,CN` 之前，完全不經國內 DNS。
  - **高速直連（`DIRECT`）**：區網／Tailscale、Apple 推送與中國大陸 CDN（App Store 下載飛快）、模組 05 中國常用 App、餓了麼／拼多多／攜程／滴滴／招行／阿里雲／騰訊等，以及未列明的國內 `.com` 站點由 `GEOIP,CN,DIRECT`（使用阿里 `223.5.5.5` + 騰訊 `119.29.29.29` 快速解析）自動直連。
  - **兜底規則（`FINAL,PROXY`）**：其餘未列明的海外／被牆網站一律走代理。

---

## 二、5 支模組總覽與一鍵匯入連結

| 模組 | 類別 | MITM | 核心用途 |
| --- | --- | --- | --- |
| `01-Privacy-Lean-AdBlock` | 隱私淨化 | 免 | 封鎖行動廣告 SDK、台灣原生廣告聯播網、Apple 非必要遙測 |
| `02-URL-Clean-NoTrack` | 瀏覽增強 | 精準白名單 | 原生 302 剝離 `utm_*`、`fbclid`、`gclid`、`si`、`vd_source`（零 JS 開銷） |
| `03-Social-Forum-WebClean` | 社群淨化 | 輕量 | 封鎖 X / Reddit / 巴哈 / Bilibili / Dcard 獨立廣告子域，導正 Reddit AMP |
| `04-AI-Apple-SmartRoute` | 智慧分流 | 免 | ChatGPT、Claude、Gemini、Perplexity、Grok、Copilot、Apple Intelligence 走 `PROXY` |
| `05-CN-Apps-Direct` | 智慧分流 | 免 | Bilibili、微信、小紅書、淘寶、抖音、網易雲、知乎等中國服務走 `DIRECT` |

在 Shadowrocket → 底部 **配置（資料夾圖示）** → 往下滑點 **模組** → 右上角 **+** → 依序貼上以下 5 條連結下載並啟用（保持 `01` → `05` 順序）：

1. **01 精簡隱私與去廣告（免 MITM）**
   ```text
   https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/modules/01-Privacy-Lean-AdBlock.sgmodule
   ```
2. **02 網址去追蹤淨化（精準白名單 MITM）**
   ```text
   https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/modules/02-URL-Clean-NoTrack.sgmodule
   ```
3. **03 社群與台灣論壇網頁淨化（輕量 MITM）**
   ```text
   https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/modules/03-Social-Forum-WebClean.sgmodule
   ```
4. **04 AI 服務與 Apple Intelligence 精準分流（免 MITM）**
   ```text
   https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/modules/04-AI-Apple-SmartRoute.sgmodule
   ```
5. **05 中國常用 App 與影音直連（免 MITM）**
   ```text
   https://raw.githubusercontent.com/XiaoRes/Shadowrocet-setting-/main/modules/05-CN-Apps-Direct.sgmodule
   ```

> [!NOTE]
> 本倉庫為 **Public** 公開倉庫，不包含任何個人代理節點、訂閱網址或 CA 憑證，所有 `raw.githubusercontent.com` 網址皆可直接在 Shadowrocket 貼上匯入與一鍵更新。

---

## 三、iOS HTTPS 解密（MITM）CA 憑證安裝與信任

僅在啟用 **模組 02**、**模組 03** 或下方 **YouTube / Netflix 上游模組** 時需要完成一次（位於底部 **配置** 分頁，非「設定」分頁）：

1. **開啟與產生憑證**：Shadowrocket → 底部 **配置（資料夾圖示）** → 點使用中設定檔（例如 `base-personal.conf`）右側 **`ⓘ`** → **HTTPS 解密** → 開啟「HTTPS 解密」開關 → 點「憑證」→ **產生新的 CA 憑證**。
2. **安裝描述檔**：點「安裝憑證」→ 允許 Safari 下載設定描述檔 → 開啟 iOS **設定** → **已下載描述檔**（或 **一般** → **VPN 與裝置管理**）→ 選擇 Shadowrocket CA 憑證 → 點右上角 **安裝** 並輸入解鎖密碼。
3. **開啟完全信任（最常漏掉）**：iOS **設定** → **一般** → **關於本機** → 滑到最底 **憑證信任設定** → 開啟 Shadowrocket CA 憑證的 **針對根憑證啟用完全信任**。
4. **切回確認**：回到 Shadowrocket → **配置** → 主設定檔 **`ⓘ`** → **HTTPS 解密**，確認開關為開啟狀態。

---

## 四、`always-reject-url-rewrite` 與網路順暢度建議

### 1. 主設定檔確認（`base-personal.conf` 已內建）
模組 03 使用 `reject-200` 類型 `[URL Rewrite]` 規則。若使用自有主設定檔，請到 **配置** → 主設定檔 → **編輯純文字**，確認 `[General]` 包含：

```ini
[General]
always-reject-url-rewrite = true
```

### 2. Shadowrocket 順暢度調校（中國大陸／深圳環境）
- **首頁 → 全域路由**：務必設為 **配置**（分流與 5 支模組才會生效）。
- **設定 → 延遲測試方法**：建議從 `TCP` 改為 **`CONNECT`**（測出真實代理可用延遲，避免假低延遲節點）。
- **設定 → 隧道 → IPv6 支援**：保持**關閉**，避免跨境節點 IPv6 不通造成雙棧超時卡頓。
- **設定 → UDP → 轉發**：中國跨境專線／機場常對 UDP 有 QoS 限速——若開啟後覺得 YouTube／IG 轉圈卡頓，**直接關閉 UDP 轉發**讓瀏覽器退回 TCP 通常會明顯變順。
- **節點挑選**：深圳連**香港**延遲最低（日常刷社群／影音最順）；若使用 ChatGPT／Claude／Gemini 遇香港 IP 地區限制，切換至**台灣／日本／新加坡／美國**節點即可。

---

## 五、上游已核實影音參考模組與防衝突守則

以下為社群長期維護的上游影音增強與雙語字幕模組，可按需在 **配置 → 模組 → +** 匯入：

- **Maasea YouTube Enhance（去廣告 / 畫中畫 / 背景播放）**
  - Raw 連結：`https://raw.githubusercontent.com/Maasea/sgmodule/master/YouTube.Enhance.sgmodule`
- **DualSubs YouTube（雙語字幕）**
  - 模組連結：`https://github.com/DualSubs/YouTube/releases/latest/download/DualSubs.YouTube.sgmodule`
  - 官方指南：<https://dualsubs.github.io/guide/youtube.html>
- **DualSubs Netflix（雙語字幕）**
  - 模組連結：`https://github.com/DualSubs/Netflix/releases/latest/download/DualSubs.Netflix.srmodule`
  - 官方指南：<https://dualsubs.github.io/guide/netflix.html>

### 防衝突守則

1. **禁止雙重去廣告**：同一時間只能啟用**一套** YouTube 去廣告模組，切勿同時開啟兩套以上 YouTube 去廣告腳本，避免回應體重複改寫導致閃退或黑屏。
2. **Maasea + DualSubs 並用設定**：同時啟用 Maasea YouTube Enhance 與 DualSubs YouTube 時，Maasea 模組參數中的「**字幕翻譯語言**」務必維持 **`off`**，將字幕處理全權交給 DualSubs。
3. **與本倉庫模組相容性**：模組 `02` 僅在網頁/分享路徑（`youtu.be/`、`www.youtube.com/watch|shorts`、`m.youtube.com/watch|shorts`）移除 `si=` 參數，不攔截 `youtubei.googleapis.com` API 或 `googlevideo.com` 串流，可與 Maasea / DualSubs 安全並用。

---

## 六、排錯清單

| 症狀 | 常見原因 | 處理方式 |
| --- | --- | --- |
| 找不到 HTTPS 解密或模組 | 點到了底部「設定（齒輪）」頁 | 切換到底部第二個 **配置（資料夾）** 分頁，點主設定檔右側 **`ⓘ`** |
| 匯入模組顯示 404 / 下載失敗 | 網路暫時受限或 Raw 網址貼錯 | 先開啟 Shadowrocket 代理連線後再點下載，並確認網址尾端無多餘空白 |
| 開啟模組 02 / 03 後網頁顯示憑證錯誤 | iOS 尚未開啟根憑證完全信任 | 前往 iOS 設定 → 一般 → 關於本機 → 憑證信任設定，開啟 Shadowrocket CA 信任 |
| 巴哈網頁廣告路徑仍出現或報錯 | 主設定關閉了 URL Rewrite 拒絕 | 確認主設定 `[General]` 內 `always-reject-url-rewrite = true` |
| 某 App 無法登入或網頁破圖 | 被上游其他模組或主規則攔截 | 在 Shadowrocket **資料** → **代理日誌** 查被 `REJECT` 的網域；5 支模組可逐一關閉二分排查 |
| ChatGPT / Claude / Gemini 提示地區不支援 | `PROXY` 所選節點本身在不支援地區 | 切換 Shadowrocket 主節點至支援地區（例如美、日、台依各服務政策而定） |
| 微信 / Bilibili 廣告未擋下 | 模組 `05` 覆蓋了 `01`/`03` 順序 | 確認 Shadowrocket 中模組 `01`、`03` 啟用且順序位於 `05` 之前 |
| 銀行 / 支付 App 連線異常 | 其他第三方模組誤加廣泛 MITM（如 `*`） | 檢查 **配置 → 主設定檔 `ⓘ` → HTTPS 解密** 主機名稱是否含 `*` 或銀行網域 |

---

## 七、本機自動化驗證

每次修改 `.sgmodule` 或 `configs/base-personal.conf` 後，執行內建驗證腳本（僅需 Python 3 標準函式庫，免安裝套件）：

```bash
python3 scripts/validate_modules.py
```

檢查項目包含：
- 中繼標頭（`#!name` / `#!desc` / `#!category`）與區段語法
- 規則策略嚴格限制為內建策略（禁止硬編碼自訂策略組名稱）
- `[MITM]` 強制使用 `hostname = %APPEND%` 且自動阻擋銀行、支付、Apple 系統、影音 CDN、SSL Pinning App 與 `*` 萬用字元
- 跨模組重複規則、策略衝突與「寬規則覆蓋細規則」優先序檢查
- 19 組確定性 302 轉址與防無窮迴圈測試（涵蓋跨模組聯動）
- `configs/base-personal.conf` 零機密（禁 `[Proxy]` / `[Proxy Group]` / CA 私鑰）、`no-resolve`、`always-reject-url-rewrite = true` 檢查
