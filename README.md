# Video Compressor (跨磁碟硬體加速影片轉檔引擎)

[English](#english) | [繁體中文](#繁體中文)

---

## 繁體中文

這是一個專為充分榨出 NVIDIA NVENC (如 RTX 3090, 4090) 算力所設計的 Python 批次影片轉檔腳本。系統採用了跨磁碟非同步 I/O 架構，能在目標硬碟自動建立與來源端完全相同的目錄結構，並內建極強的防呆機制與動態畫質策略。

### 🚀 核心亮點
*   **硬體加速 (NVENC)**：極速轉檔，支援 `hevc_nvenc` 搭配 CUDA 硬體解碼。
*   **跨磁碟拓撲複製**：遞迴掃描來源目錄（SRC_PATH），在目標硬碟（DEST_PATH）自動重建一模一樣的樹狀資料夾結構。
*   **雙情境動態編碼**：
    *   `TRAINING` (運動訓練模式)：重視肢體動作與平衡，HD 使用 CQ 22。
    *   `DASHCAM` (行車紀錄模式)：重視高速動態下的車牌銳利度，HD 使用 CQ 21。
*   **無狀態重啟 (冪等性)**：中斷後可隨時重啟，程式會自動跳過已轉檔完成的檔案。
*   **硬碟防溢位安全鎖**：每次寫入前自動檢查剩餘空間，若低於設定的閾值 (預設 10GB) 則自動暫停。
*   **即時進度條與日誌**：使用 `tqdm` 顯示精緻的轉檔進度，並將每一筆的壓縮比、耗時與大小匯出為 CSV 日誌檔。

### 🛠️ 系統需求
1.  Python 3.6+
2.  安裝 FFmpeg 並確保 `ffmpeg` 與 `ffprobe` 已加入系統環境變數。
3.  NVIDIA 顯示卡 (支援 NVENC)。
4.  Python 套件：`tqdm` (`pip install tqdm`)

### ⚙️ 使用方式
1.  開啟 `compress.py`，修改腳本最上方的 **核心參數設定區**：
    *   `MODE`: 選擇 `'TRAINING'` 或 `'DASHCAM'`。
    *   `NV_CARD`: 你的顯卡代號 (如 `"3090"`, `"4090"`，僅影響輸出檔名)。
    *   `SRC_PATH`: 原始影片所在的根目錄。
    *   `DEST_PATH`: 轉檔後要輸出的目標硬碟/資料夾。
2.  執行腳本：
    ```bash
    python compress.py
    ```

---

## English

This is a Python-based, hardware-accelerated batch video compression engine designed to fully utilize the computing power of NVIDIA NVENC (e.g., RTX 3090, 4090). It uses a cross-drive asynchronous I/O architecture to reconstruct the exact directory topology on the destination drive, featuring robust failsafes and dynamic quality matrices.

### 🚀 Core Features
*   **Hardware Acceleration (NVENC)**: Extreme compression speeds using `hevc_nvenc` combined with CUDA hardware decoding.
*   **Cross-Drive Topology Replication**: Recursively scans the source root directory (`SRC_PATH`) and automatically rebuilds the identical target folder tree on the destination drive (`DEST_PATH`).
*   **Dual-Profile Dynamic Encoding**:
    *   `TRAINING` Mode: Prioritizes body movement fluidity (HD uses CQ 22).
    *   `DASHCAM` Mode: Prioritizes license plate sharpness at high speeds (HD uses CQ 21).
*   **Stateless Resume (Idempotency)**: Interrupt and restart anytime. The script instantly skips already compressed files by checking the destination.
*   **Pre-flight Space Check**: Dynamically calculates remaining space on the destination drive before each write. Auto-halts before overflowing (default threshold: 10GB).
*   **Live Progress & Telemetry**: Beautiful CLI progress bars via `tqdm` and automated CSV logging (compress ratio, saved space, elapsed time).

### 🛠️ Prerequisites
1.  Python 3.6+
2.  FFmpeg installed with `ffmpeg` and `ffprobe` available in your system's PATH.
3.  An NVIDIA GPU with NVENC support.
4.  Python Package: `tqdm` (`pip install tqdm`)

### ⚙️ Usage
1.  Open `compress.py` and modify the **Configuration Block** at the beginning of the file:
    *   `MODE`: Set to `'TRAINING'` or `'DASHCAM'`.
    *   `NV_CARD`: Your GPU model (e.g., `"3090"`, `"4090"` - used for output file naming).
    *   `SRC_PATH`: Source directory containing your raw `.mp4` videos.
    *   `DEST_PATH`: Destination directory/drive for compressed videos.
2.  Run the script:
    ```bash
    python compress.py
    ```
