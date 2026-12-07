# 普生 P₁ 全卷原版換題

用於「普生 P₁ 全卷」「原始模板」「zip 換題」的出題要求。以[原版四頁 PDF](../../../subjects/bio/examples/bio_P2_P1_quiz.pdf)為底，將新題放進 Q01–Q50 的原題位。題序、分區、19 組 zip、7 張判讀圖、頁眉與頁腳取自原版。正解排位讀取[普生作答串](../../../subjects/bio/config.json)。

## 建立新卷

在資料倉根目錄執行。使用 Python 3.10 以上。Ubuntu／Debian 的印刷字型為 `fonts-noto-cjk` 與 `fonts-dejavu-core`。

```bash
python3 -m pip install -r data/bio/p1_zip/requirements.txt
python3 data/bio/p1_zip/build.py init bio_zip_新卷.json
python3 data/bio/p1_zip/build.py render bio_zip_新卷.json bio_zip_新卷.pdf
```

先用 `init` 建立 50 格 JSON。填妥題料並逐題解過一遍，再執行 `render`。成品是 A4 直式四頁雙欄試題卷，可用雙面長邊翻轉。

| 欄位 | 填法 |
| --- | --- |
| `n` | 原題號 1–50。依下表出同區的變式。 |
| `讀` | 中文疑問短語，例如「比例是多少」。同組 zip 的讀法一致。 |
| `題` | 英文題幹。用 `{原字}` 標記一至兩個錨點，用 `_____` 留一處答案位置。 |
| `正解` | 獨立解題後填入正確選項的文字。 |
| `誘答` | 填入有區辨力的錯誤選項。通常三個，答案落在 E 的題填四個。 |

程式將 `{原字}` 挖成 `…`，再把原字按順序列入 `@題`。同組兩題的讀法和挖空後的題幹一致，恰好一段錨點不同。先換同一個條件，再各自解題與撰寫誘答。題目太長時依報錯題號收短文字，使內容落回原題位。

Q29／Q32 示範欄位。其餘題位由 `init` 建立。

```json
{
  "items": [
    {
      "n": 29,
      "讀": "女兒帶標記占多少",
      "題": "A father carries a marker on the nonrecombining part of his {X chromosome}. Among his daughters, the fraction inheriting the paternal marker is _____.",
      "正解": "1",
      "誘答": ["0", "1/2", "1/4"]
    },
    {
      "n": 32,
      "讀": "女兒帶標記占多少",
      "題": "A father carries a marker on the nonrecombining part of his {Y chromosome}. Among his daughters, the fraction inheriting the paternal marker is _____.",
      "正解": "0",
      "誘答": ["1", "1/2", "1/4"]
    }
  ]
}
```

## 原版分區與配對

| 區 | 原題序 | zip | 原圖判讀 |
| --- | --- | --- | --- |
| Ch9-A 接收與傳訊者 | 01、02、05、06 | 01↔02、05↔06 | |
| Ch9-B 卡點與補入 | 03、04、07、08 | 03↔04、07↔08 | U、V 的訊息傳遞活性 |
| Ch12-A 週期時序與計數 | 09、10、12 | 10↔12 | 每細胞 DNA、分裂後 X |
| Ch12-B 分裂的機械與煞車 | 11、14、13 | 11↔14 | |
| Ch13-A 分的是誰 | 15、20、16 | 15↔20 | 減數分裂後 X、Y 的染色體和染色分體數 |
| Ch13-B 組合與生活史 | 17、18、19 | 18↔19 | |
| Ch14-A 乘法與反面 | 22、27、21、23 | 22↔27 | Aa × aa 的全顯性機率，U 對應四個子代，V 對應兩個 |
| Ch14-B 顯性類型 | 24、25、26、28 | 24↔25 | |
| Ch15-A 性聯遺傳 X 與 Y | 29、32 | 29↔32 | |
| Ch15-B 連鎖與地圖 | 30、31 | 30↔31 | A＝0、B＝10、C＝15 圖距單位 |
| Ch15-C 數目與結構改變 | 33、34 | 33↔34 | |
| Ch29-A 陸生衍徵 | 36、42、35 | 36↔42 | |
| Ch29-B 世代交替與優勢世代 | 37、41、40 | 37↔41 | U 為苔蘚、V 為蕨類、W 為種子植物 |
| Ch29-C 固著與維管 | 38、39 | 38↔39 | |
| Ch30-A 胚珠、花粉與雙受精 | 43、46、44 | 43↔46 | 種皮 S、胚 E、胚乳 N 的倍性 |
| Ch30-B 花、果實與種子的好處 | 47、49、48、50、45 | 47↔49、48↔50 | |

每個有圖的區至少出一道使用該區原圖的題，在題幹寫出 `In the figure` 或「如圖」並指明要讀的量。出卷前逐題核對生物機制、判讀結果與唯一正解，再抽看 PDF 四頁。
