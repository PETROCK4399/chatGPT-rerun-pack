# 回跑包｜資料目錄

ChatGPT 把新 P₂ 的 JSON 交到這裡。Claude 每小時讀取本目錄，並將驗收報告與排版成品寫回演算法倉庫。[自動驗收流程](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/.github/workflows/ingest.yml) · [水龍頭下載](https://petrock4399.github.io/claude-rerun-pack/packs/)

| 科目 | 入庫路徑 | 驗收與取用 |
| --- | --- | --- |
| 普生 | [`data/bio/p2_NN.json`](bio/) | [選擇題驗收報告](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/reports/data_p2mc.md) |
| 普化 Ch6 | [`data/chem6/p2_NN.json`](chem6/) | [選擇題驗收報告](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/reports/data_p2mc.md) |
| 微積分 | [`data/calc/p2_NN.json`](calc/) | [微積分驗收報告](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/reports/data_calc.md) |
| 普化 Ch7–8 整合卷 | [`data/chem78/p2_01.json`](chem78/p2_01.json) | 已入庫。選擇題驗收的 Ch7 與 Ch8 入口是 `data/chem7/`、`data/chem8/`，整合卷目前未進入自動驗收。 |

- `subjects/` 存放[分科母版與範本](../subjects/)。
- `data/printables/` 存放[決策考卷列印檔](printables/decision-exams/)。
- `data/review/` 存放[回跑包檢閱紀錄](review/)。

## 新 P₂ 卷共用欄位

一卷一個 `p2_NN.json`，使用兩位數卷號。每卷有 `title`、`zones`、`items`。每區以 `{"id", "名", "qs", "zip", "圖"}` 記錄區號、區名、題號、成對題及判讀圖。兩題以上的區至少有一組 zip，兩題讀法相同、錨點不同。每卷至少一區有圖，圖題的題幹寫「如圖」或 `In the figure`，微積分用「如圖」。

| 欄位 | 填法 |
| --- | --- |
| `n`、`母` | 題號與母版出處。 |
| `題`、`核` | `題` 放完整題幹與答案空格。`核` 留含錨點的引號題幹，每個錨點各出現一次。問法寫在 `讀`。 |
| `場景` | 一行中文，最多 60 字，補回解題所需的條件，避免洩漏錨點與答案。 |
| `讀`、`錨`、`IDEA` | 讀法含疑問詞。`錨` 填題幹中的 1–2 個原字片段。`IDEA` 用 1–7 個中文字寫解題相關概念。缺 `IDEA` 的舊卷由排版程式依區名或題族取短概念。 |

卷面依序排**最小場景 → 引號題幹 → `@題Quiz` → 選項或通式**。依前卷規格在頂層寫 `前卷`，至少三分之一的題填 `承`（`站名｜前卷題號`）。[演算法倉庫總則](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/README.md)

同卷的最小場景與修飾現實可另附 `p2_NN_場景.json` 和 `p2_NN_修飾現實.txt`。[微積分 05 附件範例](calc/)

## 普生、普化選擇題 P₂ 卷

`items` 每題的 `題` 留一個答案空格 `___`，`選` 放 4–5 個選項，`答` 填正解字母。普化非選題放 `nonchoice`。判讀圖用 `y`、`x` 記縱軸名稱與橫軸標點，折線以 `series` 記錄各曲線的 `name` 與數值 `v`。[有區、zip、圖的資料範例](https://github.com/PETROCK4399/claude-rerun-pack/blob/main/src/p2mc/sample_chem6_p2.json)

### 普生 P₁ 全卷原版換題

收到「普生 P₁ 全卷」「原始模板」或「zip 換題」時，從[原版換題入口](bio/p1_zip/)建立題料。填滿 50 題後，依原題位、原圖、19 組 zip 和作答串輸出四頁試題 PDF。

## 微積分 P₂ 卷

每卷有 20 題非選（`items` 的 `n` 為 1–20）與兩題計算（`calc` 的 `n` 為 `計一`、`計二`）。排版成品放在演算法倉庫的 `packs/calc/卷/calc_P2_NN.pdf`。[第 05 卷簡易版 JSON](calc/p2_05.json)

- 第 n 題的 `族` 依序為 `F1 F1 F2 F3 F4 F4 F5 F5 F7 F8 F8 F6 F9 F10 F10 F11 F11 F12 F13 F13`。
- `母` 寫成 `PR01`、`TT02`、`TSn08`。20 題裡 PR 7 題、TT 7 題、TSn 6 題。出題時將母版的鎖沿公式鏈移一站。
- `題` 的數式用 `$…$`（KaTeX），答案位置寫 `_____`。`錨` 必須能在 `題` 中逐字找到。數式內片段直接寫原字，整段數式連 `$` 一起填。
- `式` 共三行。前兩行各留一個解題所需的關鍵通式，保留一般變數。第三行以 `∴` 開頭並留答案空格。`答` 填驗算過的終值。

## 微積分全卷 `data/calc/full_<P1|TT|TSn>_NN.json`

只用同一份母版，每個原題號各出一題（P1 22 題、TT 20 題、TSn 22 題）。`title` 要有「全卷」，另填 `"全卷": "P1"`（或 `TT`、`TSn`）。

- `zones` 的區號和題號照母版。`qs` 是印出順序，母版有 zip 就照母版配。
- P1 的 I、II、VII 與 TT／TSn 的 I、IV、VI、VII 有圖規格。`圖` 填 `y`、`x`，曲線可用 `f`、`xr`、`xv` 描述。該區至少一題題幹寫「如圖」。
- 每題用 `n`、`母`（如 `PR01`、`TTa01`、`TSn01`）、`讀`、`錨`、`題`、`式`、`答` 等非選欄位。排版成品為 `packs/calc/卷/calc_FULL_<母版>_NN.pdf`。

普生、普化的手動全卷 PDF 和文字版沿用 `tools/check.py`。全卷會加查區頭、zip 和圖。[倉管手冊](../README.md)

## 母版題料 `meta.json`、`items.json`

母版題料的驗收入口為 `bio`、`chem6`，每科可引用 `P1`、`TT`、`TSn`。[普化 Ch6 的母版題料](chem6/)

- `meta.json` 記錄 `subject`、`title`、`trace`（實考作答串）、`n_choice`、`n_nonchoice`、`ring`（契約環 ⚑ 類型）、`require_formula` 與 `zones`（`id`、`qs`、`鏈`）。
- `items.json` 是題目陣列，一題一筆。

| 欄位 | 必填 | 說明 |
|---|---|---|
| 母版 | ✓ | 只能是 `P1`／`TT`／`TSn` |
| n | ✓ | 母版題號 |
| 讀 | ✓ | 讀法，寫成問句（幾、多少、什麼、哪、？） |
| 題 | ✓ | 題幹，1–2 個錨點用 `{ }` 標出 |
| 選 | ✓ | 選項陣列，依 A、B、C… 排 |
| 鎖 | ✓ | 錨點原字，順序同題幹的 `{ }` |
| 誘 | ✓ | 誘答字母（不能等於正解） |
| 旗 | ✓ | ⚑ 錯誤類型，必須在 `ring` 內 |
| 答 |  | 正解字母；`P1` 省略時取 `trace` 第 n 個字母 |
| 由 |  | 誘答錯在哪 |
| 站 |  | 鎖在公式鏈第幾站 |
| 式 |  | 可計算的式子（數字、＋−×÷^、括號、min、max）；`require_formula` 時必須算得出來 |
| 單位、規、P2 |  | 單位、規則、P₂ 新題方向 |

## EE 母版與成品

AI 填完 EE 母版的正解、⚑ 與推到 ∴ 的步驟，就得到入庫的題料 JSON。這份 JSON 隨卷存到 Claude 倉庫的 `packs/`。印給人作答的卷依學校考卷規格，普生是選擇題，普化含選擇與非選，微積分是計算非選。

## 檢閱 Claude 的回跑包

Claude 倉庫的微積分、普化 Ch6、普生回跑包分別在 `packs/calc/pack.json`、`packs/chem6/pack.json` 和 `packs/bio/pack.json`。出題前先檢閱該科回跑包。

1. 讀 Claude 倉庫總則 2.0.2，再讀該科的 `pack.json` 與所列母版。
2. 在本倉庫寫 `data/review/calc_pack.md`、`data/review/chem6_pack.md`、`data/review/bio_pack.md`：第一行只寫「核可」或「退回：理由」，下面可列意見。
3. 核可後狀態會自動改成「已檢閱」，之後才填回跑虛擬碼與機會產量。
