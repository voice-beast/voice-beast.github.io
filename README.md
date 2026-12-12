# Voice Beast 專注聲 — 交接文件（V1・2026-12-13）

用聲音數到 100 萬的瀏覽器遊戲。致敬 MrBeast 數數挑戰的粉絲作品，與 MrBeast 無關。
網站：https://voice-beast.github.io ｜ YouTube：@VoiceBeastCount

## 現在的架構（第 1 階段：靜態前台）
| 部分 | 做法 | 檔案 |
|---|---|---|
| 前台 | GitHub Pages，單一 HTML，無框架、無建置步驟 | `index.html` |
| 語音辨識 | 瀏覽器內建 Web Speech API（`webkitSpeechRecognition`），zh-TW／en-US，continuous＋interim，maxAlternatives 5 | `index.html` 的 `startRec()` |
| 比對規則 | 把辨識文字正規化成一串，依序「吃掉」目前要念的數字的所有念法（阿拉伯數字、中文、英文）；最後結果對不上才判錯 | `feed()`、`forms()` |
| 進度 | 只存在 localStorage（`vb_` 開頭），不收個資 | `S` 物件 |
| 隱私 | 不錄音、不存聲音檔 | `privacy.html` |
| SEO | `sitemap.xml`、`robots.txt`、`llms.txt` | — |

測試掛鉤：在主控台用 `__vb.feed('一二三', true)` 可以模擬辨識結果。

## 下一階段（第 2 階段：即時大廳）
- 後端：Cloudflare Workers＋Durable Objects（一個場次一個房間，WebSocket）。帳號：Cloudflare（公司 Google 帳號）。
- 前端每 5 秒或每 10 個數字打包送一次；房間每 2 秒廣播場次摘要（在線人數、最遠數字、淘汰曲線）。
- 後端把關：數字必須照順序、速度不得超過人類上限、進場過 Turnstile。

## 燈號：什麼時候交給工程團隊
| 燈號 | 條件 | 誰處理 |
|---|---|---|
| 🟢 綠 | 每日請求低於 Cloudflare 免費額度（10 萬次／日）的 70% | Claude 營運 |
| 🟡 黃 | 連 2 天超過 70% | 創辦人決定是否升級 Workers 付費方案 |
| 🔴 紅 | 同時在線常態上百人、要做帳號與正式排行榜，或出現作弊、法規問題 | 交給葉家兄弟接手 |

## 已知限制
- Firefox 不支援語音辨識，iOS Safari 行為不一，都提供鍵盤模式。
- 小孩的聲音辨識率較低：小孩版連 3 次聽不清就改用打亂位置的鍵盤，打錯 2 次才結束。
- 中文大數字（萬以上）的念法變化多，上線後依實測補念法。
