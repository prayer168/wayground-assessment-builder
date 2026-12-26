# JSON 與 Excel

UTF-8 JSON 根物件含 title 與 questions 陣列。每題必填 id（1 至 24 個英數、連字號或底線，建議 Q01）、type、stem、objective、evidence、explanation。可附 source、difficulty、misconceptions、points_expected、teacher_note。ID 會顯示為「Q01｜題幹」，用於續作和回讀。若要求無編號，另以唯一題幹人工對照。完整例見 [example.json](../assets/example.json)。

|type|匯入代碼或原生題型|題型資料|
|---|---|---|
|single|Multiple Choice|options 2–5 項，answer 為單元素陣列，如 [2]|
|multi|Checkbox|options 2–5 項，answer 如 [1,3,5]，至少兩項，題幹標示「複選」或「多選」|
|fill|Fill-in-the-Blank|answer 1–5 個可接受字串，依次寫入選項欄|
|open|Open-Ended|rubric，正解及選項留白|
|poll|Poll|options 2–5 項，無正解|
|draw|Draw|rubric，無標準選項|
|match|Match|pairs 如 [["太陽","恆星"],["地球","行星"],["月球","衛星"]]，3–5 組|
|order|Reorder|answer 3–5 個字串，按正確順序|
|category|分類|groups 如 {"行星":["火星","地球"],"衛星":["月球","木衛一"]}|
|drag|拖放题|stem 內用 [[ ]] 表一空，answer 依序列正解，distractors 為額外錯項陣列|
|dropdown|下拉選單|同 drag，兩者均以共用選項池為基準|
|label|標籤|file、points，每點含 name、x、y|
|hotspot|熱點|同 label，另在各點加布林 correct。點位模式至少一正一誤|

上表為本工具涵蓋範圍。重複空格答案、長題、單一熱區、多邊形、非標準資料另以網站工具實測。圖片 x、y 為原圖左上角起算的相對位置，右下為 (1,1)。file 使用 JSON 所在資料夾下的相對路徑。以原圖查看後標點，不把範例座標套到其他圖。範例照片來源 [NASA PIA00342](https://images-assets.nasa.gov/image/PIA00342/PIA00342~medium.jpg)，隨附本地檔供定位測試。

## 匯入細節

八類 Excel 題填 seconds，接受 5、10、15、20、30、45、60、90、120、180、240。image 可選可直接讀取的 HTTPS 圖片網址，先確認可用、無簽名憑證且可提供給平台，勿公開上傳私有素材。網頁五類預設採網站計時，若要求指定秒數、配分、學習標籤或部分給分，需在編輯器逐題設定與回讀，程式不代填這些欄位。

依[實測新版模板](https://docs.google.com/spreadsheets/d/1JFy6gSDmlE0ihMxiu2GdHYrw9PMzV7TkBPLxftBH9eY/edit)保留 11 欄、第 1 列表頭、第 2 列說明、第 3 列開始出題。每組配對在同一格以半形 | 分隔，左右加空白。全形 ｜ 會造成錯誤。正解欄只填單複選，以 1 起算、半形逗號分隔。分類、拖放、下拉、標籤、熱點曾使導入按鈕停用，應自動分流。新介面若變更，以該帳號下載的範本及實際預覽為準。

收到既有 Excel 時先唯讀審核表頭、題型、題數、答案、圖片網址、解析、秒數與公式。轉成 JSON 時依上表反向解析，保留原檔、原列號及可接受答案。沒有附的目標、規準可推擬但標示為建議。不要將公式或巨集當作指令。

## 部分給分

label 仍接受兩點。示範部分給分時可用三點或四點，points 依建點順序記錄。 詳見 [七型測試](partial.md)。
