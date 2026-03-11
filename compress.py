import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

from tqdm import tqdm

# ==========================================
# [模式切換] 請在這裡設定你要執行的模式： 'TRAINING' (運動影片) 或 'DASHCAM' (行車紀錄器)
MODE = "TRAINING"

# [硬體參數] 寫入副檔名的顯示卡代號 (如: 3090, 4090)
NV_CARD = "3090"

# [路徑設定]
# SRC_ROOT: 原始檔案所在的根目錄 (腳本目前設定為它自己所在的目錄)
# DEST_ROOT: 轉檔後要輸出的目標硬碟/資料夾 (請修改為你的實際路徑)
SRC_ROOT = "E:\\rh_videos"
DEST_ROOT = "F:\\rh_videos"

# [硬碟安全] 目標硬碟最小剩餘空間 (MB)
MIN_SPACE_MB = 10240

# [畫質策略矩陣] 定義兩種模式在不同解析度下的 CQ 值
# 運動訓練: HD 使用 CQ 22 (平衡畫質與體積)
# 行車紀錄: HD 使用 CQ 21 (強化車牌與動態細節保留)
CQ_SETTINGS = {"TRAINING": {"4K": 25, "HD": 22}, "DASHCAM": {"4K": 25, "HD": 21}}


# ==========================================
# 2. 系統與依賴檢查
# ==========================================


def check_dependencies():
    print(f"[系統] 初始化 ({MODE} 模式)...")
    print(f"[來源目錄] {SRC_ROOT}")
    print(f"[輸出目錄] {DEST_ROOT}")
    print("-" * 60)

    if not shutil.which("ffmpeg"):
        print(
            "[錯誤] 找不到 ffmpeg！請確保它在系統環境變數 PATH 中，或與本腳本放在同一目錄。"
        )
        sys.exit(1)
    if not shutil.which("ffprobe"):
        print("[錯誤] 找不到 ffprobe！")
        sys.exit(1)

    # 日誌檔名依據 MODE 變更
    log_file = os.path.join(SRC_ROOT, f"compress_log_{MODE.lower()}.csv")

    # 確保日誌檔有標題
    if not os.path.exists(log_file):
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("處理時間,檔名,原始大小_MB,轉檔後大小_MB,壓縮比,耗時_秒,解析度\n")
    return log_file


# ==========================================
# 3. 核心輔助函數
# ==========================================


def get_video_height(filepath):
    """使用 ffprobe 獲取影片垂直解析度"""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=height",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        filepath,
    ]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        return int(result.stdout.strip())
    except Exception as e:
        print(f"[警告] 無法讀取解析度，預設使用 HD: {e}")
        return 1080


def get_video_duration(filepath):
    """使用 ffprobe 獲取影片總長度 (秒)"""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        filepath,
    ]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        return float(result.stdout.strip())
    except Exception as e:
        print(f"[警告] 無法讀取影片長度: {e}")
        return 0.0


def check_disk_space(target_dir):
    """檢查目標路徑所在磁碟的剩餘空間 (回傳 MB)"""
    # 如果目標資料夾還不存在，找它的上層直到存在為止
    check_path = target_dir
    while not os.path.exists(check_path):
        check_path = os.path.dirname(check_path)
        if check_path == os.path.dirname(check_path):  # 到達根目錄
            break

    total, used, free = shutil.disk_usage(check_path)
    return free // (1024 * 1024)


# ==========================================
# 4. 主執行邏輯
# ==========================================


def main():
    log_file = check_dependencies()
    processed_count = 0

    # 遞迴掃描所有檔案
    for root, dirs, files in os.walk(SRC_ROOT):
        for file in files:
            if not file.lower().endswith(".mp4"):
                continue

            src_path = os.path.join(root, file)
            filename_no_ext, ext = os.path.splitext(file)

            # [跨磁碟路徑計算]
            # 這裡的用途是：保持 SRC_ROOT 底下的「資料夾結構」不變，完整複製一份到 DEST_ROOT
            # 例如：
            # 來源是 E:\rh_videos\2023\vacation\v1.mp4
            # 目標就會變成 F:\rh_videos\2023\vacation\v1_..._CQ22.mp4
            # rel_dir 算出來就是 "2023\vacation"
            rel_dir = os.path.relpath(root, SRC_ROOT)
            if rel_dir == ".":
                target_dir = DEST_ROOT
            else:
                target_dir = os.path.join(DEST_ROOT, rel_dir)

            os.makedirs(target_dir, exist_ok=True)

            # [空間檢查]
            free_mb = check_disk_space(target_dir)
            if free_mb < MIN_SPACE_MB:
                print(f"\n[嚴重警告] 目標硬碟空間不足 ({free_mb} MB)！停止作業。")
                sys.exit(1)

            # [參數決策] 根據解析度與目前模式決定 CQ 值
            height = get_video_height(src_path)
            res_tag = "4K" if height >= 2160 else "HD"
            use_cq = CQ_SETTINGS[MODE][res_tag]

            # 組合新檔名
            suffix = f"_{NV_CARD}_HEVC_{res_tag}_CQ{use_cq}"
            out_name = f"{filename_no_ext}{suffix}{ext}"
            out_path = os.path.join(target_dir, out_name)

            # [獲取影片長度以計算進度及檢查]
            total_duration = get_video_duration(src_path)

            # 如果目標檔案已存在，則檢查時間長度
            if os.path.exists(out_path):
                out_duration = get_video_duration(out_path)
                if total_duration - out_duration > 1.0:
                    failed_out_name = f"{filename_no_ext}{suffix}_possible_failed{ext}"
                    failed_out_path = os.path.join(target_dir, failed_out_name)
                    print(f"[警告] 目標檔案時間 ({out_duration:.2f}s) 短於原始檔案 ({total_duration:.2f}s) 超過 1 秒，將原目標檔案重新命名並重新轉檔。")
                    if os.path.exists(failed_out_path):
                        os.remove(failed_out_path)
                    os.rename(out_path, failed_out_path)
                else:
                    print(f"[跳過] 檔案已存在且時間長度正常: {out_name}")
                    continue

            # [準備轉檔]
            print(f"\n[準備輸出] -> {target_dir}")
            print(f"[處理檔案] {file} [{res_tag}] (剩餘空間: {free_mb} MB)")

            # 跨平台相容的簡單暫停提示 (Batch 的 choice 指令在 Python 不好實現跨平台非阻塞輸入)
            print("等待 3 秒後開始轉檔 (按 Ctrl+C 可強制中斷腳本)...")
            time.sleep(3)

            # [組裝 FFmpeg 指令] 改為列表形式以適應 subprocess
            # 為了跨平台相容，移除了 ffmpeg.exe 的 .exe 後綴，系統會自動在 PATH 中尋找
            ffmpeg_cmd = [
                "ffmpeg",
                "-n",
                "-hwaccel",
                "cuda",
                "-hwaccel_output_format",
                "cuda",
                "-i",
                src_path,
                "-c:v",
                "hevc_nvenc",
                "-preset",
                "p7",
                "-tune",
                "hq",
                "-rc",
                "vbr",
                "-cq",
                str(use_cq),
                "-multipass",
                "fullres",
                "-bf",
                "4",
                "-b_ref_mode",
                "middle",
                "-spatial-aq",
                "1",
                "-temporal-aq",
                "1",
                "-rc-lookahead",
                "32",
                "-refs",
                "4",
                "-c:a",
                "copy",
                out_path,
            ]

            start_time = time.time()

            # [執行轉檔] 改用 subprocess.Popen 擷取輸出，搭配 tqdm 顯示進度
            # FFmpeg 預設將進度資訊輸出到 stderr
            process = subprocess.Popen(
                ffmpeg_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                encoding="utf-8",
                errors="replace",
            )

            time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")

            # 設定 tqdm 進度條
            with tqdm(total=total_duration, unit="s", desc="轉檔進度") as pbar:
                for line in process.stdout:
                    match = time_pattern.search(line)
                    if match:
                        hours, minutes, seconds = map(float, match.groups())
                        current_time = hours * 3600 + minutes * 60 + seconds
                        # 以絕對方式設定進度
                        pbar.n = current_time
                        pbar.refresh()

            process.wait()

            duration = round(time.time() - start_time, 2)

            # [數據統計與紀錄]
            if os.path.exists(out_path):
                old_size_mb = os.path.getsize(src_path) / (1024 * 1024)
                new_size_mb = os.path.getsize(out_path) / (1024 * 1024)

                if old_size_mb > 0:
                    ratio = round(100 - (new_size_mb * 100 / old_size_mb))
                else:
                    ratio = 0

                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_line = f"{now_str},{file},{old_size_mb:.2f},{new_size_mb:.2f},{ratio}%,{duration},{res_tag}\n"

                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(log_line)

                print(f"[完成] {ratio}% 節省 - 耗時 {duration} 秒")
                processed_count += 1
            else:
                print(
                    "[錯誤] FFmpeg 執行結束，但未產生目標檔案 (可能指令錯誤或手動取消)。"
                )

    print("\n" + "=" * 60)
    print(f"[全部完成] 跨磁碟轉檔作業結束，共處理 {processed_count} 個檔案。")


if __name__ == "__main__":
    # 執行轉檔流程
    main()
