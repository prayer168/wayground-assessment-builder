# Wayground Assessment Builder

用繁體中文建立 Wayground（原 Quizizz）題庫。先在電腦檢查題幹與解析，再將適合匯入的題目做成 Excel，其餘題型依建題清單在網站完成。

**[下載完整安裝包 ZIP](https://github.com/prayer168/wayground-assessment-builder/releases/download/workshop-2026.12.26/wayground-assessment-builder-2026.12.26.zip)**　·　[發布紀錄](https://github.com/prayer168/wayground-assessment-builder/releases/tag/workshop-2026.12.26)　·　[工作坊教材與講義](https://prayer168.github.io/science-portal/workshop-20261226/)

本版採用 2026 年 12 月 26 日工作坊實測的技能包，發布標籤為 `workshop-2026.12.26`。

## 安裝到 Codex

1. 下載上方 ZIP 並全部解壓縮。找到直接含有 `SKILL.md` 的 `wayground-assessment-builder` 資料夾。請保留子資料夾。
2. 將整個資料夾放入下表的技能目錄。若已有同名版本，先把舊版移到技能目錄外備份。若自訂了 `CODEX_HOME`，請用其下的 `skills` 目錄。
3. 重新啟動 Codex，開啟新對話，貼上第一個範例。若找不到技能，檢查是否多包了一層同名資料夾。

| 系統 | 技能目錄 |
|---|---|
| Windows | `%USERPROFILE%\.codex\skills\` |
| macOS、Linux | `~/.codex/skills/` |

也可以直接請 Codex 安裝指定版本。

> 請從 https://github.com/prayer168/wayground-assessment-builder 的 `workshop-2026.12.26` 標籤安裝根目錄技能 `wayground-assessment-builder`。先檢查同名版本，保留我的既有修改。安裝後確認 SKILL.md 能被讀取。

## 第一次練習

> 請用 `$wayground-assessment-builder` 讀取隨附的 `assets/plants/bank.json`。只做本機檢查，把 Excel、互動題清單、圖片及教師審題稿輸出到目前工作區的 plants-build。先不要登入或上傳。

預期看到 **Excel 8 / Browser 5 / Total 13**。開啟 `import.xlsx` 檢查 Q02 是否保留三個正解，再開啟 `review.md` 比較 Q09 的直接觀察與原因推測。

| 工作階段 | 本例題型 |
|---|---|
| Excel 匯入 Q01–08 | 單選、多選、填空、開放式、投票、塗鴉、配對、排序 |
| 網站建置 Q09–13 | 分類、拖放、下拉選單、圖片標籤、熱點 |

課堂基本版做到 Q09 即可。若要完成全部題型，先核對圖片標籤與熱點位置，再驗證計分。

### 使用教師帳號建立草稿

> 請用 `$wayground-assessment-builder` 將已審核的 plants-build 題庫加入我已登入的 Wayground 教師帳號。先查重，再匯入 8 題並補足 5 題。核對題型、圖片、正解與解析，保留未發布草稿，不指派給學生。

修改既有作品時請提供原測驗網址、題號與修改內容。要發布、指派或開始活動時請另行指明範圍。

## 本機工具

以下在技能目錄中執行，使用 Python 3.10 以上。可先啟用自己的虛擬環境。輸出資料夾請選尚未使用的位置。

```sh
python -m pip install openpyxl
python -X utf8 scripts/bank.py assets/plants/bank.json ../plants-build
```

本例會建立 `import.xlsx`、`plan.json`、`bank.json`、`review.md` 和 `media/`。Excel 只含可直接匯入的 8 題。要使用內附瀏覽器腳本或離線自測，另執行下列指令。

```sh
python -m pip install Pillow playwright
python -m playwright install chromium
python -X utf8 scripts/selftest.py
```

自測使用本機模擬表單與範例紀錄。看到 `Offline checks passed` 代表本機測試通過。教師帳號可用功能及學生端給分仍須在實際作品檢查。

## 延伸範例與查核

- [食蟲植物題庫](assets/plants/bank.json) 與 [月相三標籤](assets/moon/bank.json)、[月相四標籤](assets/moon4/bank.json) 可比較題型設定。
- [題庫格式](references/schema.md) 和 [命題品質](references/quality.md) 說明題目欄位及審題原則。
- [瀏覽器操作](references/browser.md)、[原題修改](references/update.md) 與 [驗收表](references/verification.md) 供教師端使用。
- [學生端操作](references/student.md) 及 [七種題型部分給分](references/partial.md) 說明如何檢查試玩結果。
- 通用測試圖來自 [NASA PIA00342](https://images-assets.nasa.gov/image/PIA00342/PIA00342~medium.jpg)。

## 課堂使用提醒

請自行在瀏覽器登入教師帳號。不要把密碼、驗證碼、瀏覽器設定檔或可識別學生的資料放進題庫或提交至 GitHub。平台介面與方案可能改變，請先用小份草稿確認功能。Wayground 的商標與服務屬其原權利人。本專案為教師工作坊教材。
