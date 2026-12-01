# Shadowrocket 個人精簡模組集

精簡、低耗電、免維護的 iOS **Shadowrocket** `.sgmodule` 模組集合。所有模組只使用內建策略（`DIRECT` / `PROXY` / `REJECT*`），可直接疊加在任何既有主設定檔之上，並透過自動化腳本驗證語法、MITM 安全與 302 防迴圈。

---

## 一、5 支模組總覽

| 模組 | 類別 | MITM | 核心用途 |
| --- | --- | --- | --- |
| `01-Privacy-Lean-AdBlock` | 隱私淨化 | 免 | 封鎖行動廣告 SDK、台灣原生廣告聯播網、Apple 非必要遙測 |
| `02-URL-Clean-NoTrack` | 瀏覽增強 | 精準白名單 | 原生 302 剝離 `utm_*`、`fbclid`、`gclid`、`si`、`vd_source`（零 JS 開銷） |
| `03-Social-Forum-WebClean` | 社群淨化 | 輕量 | 封鎖 X / Reddit / 巴哈 / Bilibili / Dcard 獨立廣告子域，導正 Reddit AMP |
| `04-AI-Apple-SmartRoute` | 智慧分流 | 免 | ChatGPT、Claude、Gemini、Perplexity、Grok、Copilot、Apple Intelligence 走 `PROXY` |
| `05-CN-Apps-Direct` | 智慧分流 | 免 | Bilibili、微信、小紅書、淘寶、抖音、網易雲、知乎等中國服務走 `DIRECT` |

> [!TIP]
> - 模組 `01`、`04`、`05` 完全**免開 MITM**，零解密耗電。
> - 模組 `02`、`03` 使用 `hostname = %APPEND%`，絕不覆蓋既有設定，且刻意排除銀行支付、Apple 系統、影音串流 CDN 與 SSL Pinning App。
> - 建議在 Shadowrocket 模組列表中保持 `01` → `05` 順序，確保 `01`/`03` 的廣告子網域封鎖優先於 `05` 的父網域直連。

---

## 二、一鍵匯入連結（Raw URLs）

在 iPhone 開啟 Shadowrocket → **設定** → **模組** → 右上角 **+** → 貼上以下網址下載：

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

> [!WARNING]
> **Private 倉庫注意**：若本倉庫維持 **Private** 狀態，Shadowrocket 直接請求上述 `raw.githubusercontent.com` 網址會回傳 `404`。請二選一：
> - 確認倉庫內無個人節點/敏感資訊後，於 GitHub Settings 改為 **Public**（最省事，支援一鍵更新）。
> - 維持 Private：改用 GitHub 網頁點進檔案按 **Raw** 取得臨時 Token 連結匯入，或將 `.sgmodule` 存到 iCloud Drive 後從 Shadowrocket 本機匯入。

---

## 三、iOS HTTPS 解密（MITM）CA 憑證安裝與信任

僅在啟用 **模組 02**、**模組 03** 或下方 **YouTube / Netflix 上游模組** 時需要完成一次：

1. **產生憑證**：Shadowrocket → **設定** → **HTTPS 解密** → 開啟「HTTPS 解密」→ 點「憑證」→ **產生新的 CA 憑證**。
2. **安裝描述檔**：點「安裝憑證」→ 允許 Safari 下載設定描述檔 → 開啟 iOS **設定** → **已下載描述檔**（或 **一般** → **VPN 與裝置管理**）→ 選擇 Shadowrocket CA 憑證 → 點右上角 **安裝** 並輸入解鎖密碼。
3. **開啟完全信任（最常漏掉）**：iOS **設定** → **一般** → **關於本機** → 滑到最底 **憑證信任設定** → 開啟 Shadowrocket CA 憑證的 **針對根憑證啟用完全信任**。
4. **切回確認**：回到 Shadowrocket → **HTTPS 解密** 確認開關為開啟狀態。

---

## 四、`always-reject-url-rewrite` 重要提醒

模組 03 使用了 `reject-200` 類型的 `[URL Rewrite]` 規則（例如清除巴哈姆特網頁廣告路徑 `/ajax/ad_*`）。請確認主設定檔 `[General]` 區段已啟用：

```ini
[General]
always-reject-url-rewrite = true
```

或在 Shadowrocket 內檢查：**設定** → 點選使用中的主設定檔 → **編輯純文字**，確認未將 `always-reject-url-rewrite` 設為 `false`（否則部分 `reject-*` 重寫規則會被略過而不生效）。

---

## 五、上游已核實影音參考模組與防衝突守則

以下為社群長期維護的上游影音增強與雙語字幕模組，可按需直接從上游匯入：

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
| 匯入模組顯示 404 / 下載失敗 | 倉庫為 Private 或網路暫時受限 | 改為 Public、或從 GitHub 網頁按 Raw 複製帶 Token 連結匯入 |
| 開啟模組 02 / 03 後網頁顯示憑證錯誤 | iOS 尚未開啟根憑證完全信任 | 前往 iOS 設定 → 一般 → 關於本機 → 憑證信任設定，開啟 Shadowrocket CA 信任 |
| 巴哈網頁廣告路徑仍出現或報錯 | 主設定關閉了 URL Rewrite 拒絕 | 確認主設定 `[General]` 內 `always-reject-url-rewrite = true` |
| 某 App 無法登入或網頁破圖 | 被上游其他模組或主規則攔截 | 在 Shadowrocket **資料** → **代理日誌** 查被 `REJECT` 的網域；本倉庫 5 支模組可逐一關閉二分排查 |
| ChatGPT / Claude / Gemini 提示地區不支援 | `PROXY` 所選節點本身在不支援地區 | 切換 Shadowrocket 主節點至支援地區（例如美、日、台依各服務政策而定） |
| 微信 / Bilibili 廣告未擋下 | 模組 `05` 覆蓋了 `01`/`03` 順序 | 確認 Shadowrocket 中模組 `01`、`03` 啟用且順序位於 `05` 之前 |
| 銀行 / 支付 App 連線異常 | 其他第三方模組誤加廣泛 MITM（如 `*`） | 檢查 **HTTPS 解密** → 主機名稱是否含 `*` 或銀行網域；本倉庫所有模組均已排除高風險網域 |

---

## 七、本機自動化驗證

每次修改 `.sgmodule` 後，執行內建驗證腳本（僅需 Python 3 標準函式庫，免安裝套件）：

```bash
python3 scripts/validate_modules.py
```

檢查項目包含：
- 中繼標頭（`#!name` / `#!desc` / `#!category`）與區段語法
- 規則策略嚴格限制為內建策略（禁止硬編碼自訂策略組名稱）
- `[MITM]` 強制使用 `hostname = %APPEND%` 且自動阻擋銀行、支付、Apple 系統、影音 CDN、SSL Pinning App 與 `*` 萬用字元
- 跨模組重複規則、策略衝突與「寬規則覆蓋細規則」優先序檢查
- 19 組確定性 302 轉址與防無窮迴圈測試（涵蓋跨模組聯動）
