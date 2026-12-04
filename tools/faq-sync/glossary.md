# FAQ 翻譯規則（給 AI 看的）

這份檔案會整份交給 AI，當作翻譯英文、日文的規則。
要調整翻譯，改這份就好，不用改程式。改完之後只會影響「之後新翻的段落」；要讓全部重翻，到 GitHub Actions 按 Run workflow 時勾「全部重翻」。

## 不翻譯、照原樣寫的名稱

大小寫照這裡寫，就算中文原稿寫錯（例如 bind ip、Datadrive、VGPU），也要改成這裡的寫法：

VM, Container, DataDrive, Snapshot, Storage, Storage Space, Image, Auto Deploy, Port Forwarding, SDK API, SDK Token, Bind IP, Public IP, URL, vGPU, MIG, NCCL, VNC, JupyterLab, ComfyUI, FramePack, Windows Server, Ubuntu, Docker, K8s, GitHub, Gmail, Discord, Line

平台介面上的按鈕和分頁名稱也照原樣保留英文，例如：
`New Port Forwarding`、`Access`、`Monitor`、`Take Snapshot`、`Copy`、`Modify`、`Update`、`Upgrade`、`Checkout`、`Download`、`Platform Setting`、`New Token`

## 用詞對照表（中文 → 英文 → 日文）

| 中文 | 英文 | 日文 |
|---|---|---|
| 實例 | instance | インスタンス |
| 釋放 | release | 解放 |
| 建立 | create | 作成 |
| 連接埠、port | port | ポート |
| 映像檔、Image | Image | イメージ |
| 儲存空間 | storage | ストレージ |
| Storage 方案 | Storage plan | Storage プラン |
| 計費 | billing | 課金 |
| 儲值 | top-up | チャージ |
| 點數、credits | credits | クレジット |
| 掛載 | mount | マウント |
| 快照 | Snapshot | Snapshot |
| 對外網址 | public URL | 外部公開 URL |
| 補償 | compensation | 補償 |
| 聯繫我們 | Contact Us | お問い合わせ |

## 章節標題（中文 → 英文 → 日文）

| 中文 | 英文 | 日文 |
|---|---|---|
| 實例類型與權限 | Instance Types and Permissions | インスタンスの種類と権限 |
| 連線與連接埠 | Connections and Ports | 接続とポート |
| DataDrive | DataDrive | DataDrive |
| Snapshot | Snapshot | Snapshot |
| Storage 方案 | Storage Plans | Storage プラン |
| 自訂映像檔 | Custom Images | カスタムイメージ |
| Auto Deploy 與 API 自動化 | Auto Deploy and API Automation | Auto Deploy と API による自動化 |
| 網路與企業方案 | Network and Enterprise Plans | ネットワークと企業向けプラン |
| GPU 資源 | GPU Resources | GPU リソース |
| 應用程式（ComfyUI、FramePack） | Applications (ComfyUI, FramePack) | アプリケーション（ComfyUI、FramePack） |
| 帳號、計費與儲值 | Account, Billing, and Top-Up | アカウント、課金、チャージ |
| 服務保障與補償 | Service Guarantees and Compensation | サービス保証と補償 |

## 寫作規則

### 共通
- 意思要跟中文一樣，不增加、不刪減內容。
- 反引號（`...`）裡的內容、程式碼區塊、網址、連結的目標、email、數字，一個字都不能改。只翻連結上顯示的文字。
- 引號用直的 `"`，不要用彎引號 “ ”。
- 文章開頭的介紹，英文用 "This page ..."，日文用「本ページでは…」。

### 英文
- 一般說明文件的語氣，清楚、簡潔。
- 每一題的問題寫成完整的問句。
- 例子用 "for example" 或 "e.g."，同一題裡統一。

### 日文
- 用です／ます體。
- 請對方做事時用「ご参照ください」「お気軽に…ください」這類語氣。
- 日文和英文、數字之間加半形空格，例如「Docker や K8s」「2 種類」「8000 番ポート」。
- 標點用全形：「（）」「、」「：」。但反引號裡的內容不能改成全形。
- 「port」一律寫成「ポート」，不要直接寫英文 port。
