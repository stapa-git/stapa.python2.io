# -*- coding: utf-8 -*-
"""
EdgeCleanupApp.py
Microsoft Edge (Chromium) の キャッシュ / Cookie / 閲覧履歴 を選択して削除できる
Windows向けデスクトップアプリ（Tkinter）

使い方:
- Python 3.8+ がインストールされた Windows で、ダブルクリック or `python EdgeCleanupApp.py` で起動
- チェックを入れて [実行] を押すと、現在ユーザーの全プロファイル (Default, Profile 1,2,...) から選択項目を削除
- 実行中は Edge を強制終了します (起動中だと削除できないため)

注意:
- Cookie を削除するとサイトのログイン状態が失われます
- 閲覧履歴を削除すると履歴・よく見るサイト等が消えます

配布用EXE化:
- `pip install pyinstaller`
- `pyinstaller --noconsole --onefile EdgeCleanupApp.py`
"""

import os
import re
import sys
import stat
import shutil
import threading
import subprocess
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ---------- ユーティリティ ----------

def get_localappdata():
    return os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")

def log_path():
    return os.path.join(get_localappdata(), "Temp", "EdgeCleanupApp.log")

def append_log(text_widget, msg):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}\n"
    if text_widget is not None:
        text_widget.configure(state="normal")
        text_widget.insert("end", line)
        text_widget.see("end")
        text_widget.configure(state="disabled")
        text_widget.update_idletasks()
    try:
        lp = log_path()
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        with open(lp, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass

def stop_edge(text_widget=None):
    # Edgeプロセスを強制終了
    try:
        append_log(text_widget, "Edge を終了します...")
        subprocess.run(["taskkill", "/IM", "msedge.exe", "/F"], capture_output=True, text=True)
        # 少し待つ
        time_wait = 0.4
        import time as _t
        _t.sleep(time_wait)
    except Exception as e:
        append_log(text_widget, f"Edge停止でエラー: {e}")

def get_edge_profiles():
    # ユーザーデータ: %LOCALAPPDATA%\Microsoft\Edge\User Data
    base = os.path.join(get_localappdata(), r"Microsoft\Edge\User Data")
    if not os.path.isdir(base):
        return []
    # Default と Profile N を対象
    profs = []
    for name in os.listdir(base):
        full = os.path.join(base, name)
        if os.path.isdir(full) and (name == "Default" or re.match(r"^Profile \d+$", name)):
            profs.append(full)
    return profs

def on_rm_error(func, path, exc_info):
    # 読み取り専用属性などで削除できない場合の対処
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

def remove_path(path, text_widget=None):
    if os.path.exists(path):
        try:
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path, onerror=on_rm_error)
            else:
                os.remove(path)
            append_log(text_widget, f"削除: {path}")
        except Exception as e:
            append_log(text_widget, f"失敗: {path} -> {e}")

# ---------- 削除処理 ----------

CACHE_DIRS = [
    r"Cache",
    r"Code Cache",
    r"GPUCache",
    r"DawnCache",
    r"ShaderCache",
    r"Service Worker\CacheStorage",
]

COOKIE_TARGETS = [
    r"Network\Cookies",
    r"Network\Cookies-journal",
    r"Cookies",
    r"Cookies-journal",
]

COOKIE_SITE_DATA_DIRS = [
    r"Service Worker\ScriptCache",
    r"Service Worker\Database",
    r"Local Storage",
    r"IndexedDB",
    r"Storage",
    r"WebStorage",
]

HISTORY_TARGETS = [
    r"History",
    r"History-journal",
    r"History Provider Cache",
    r"Visited Links",
    r"Top Sites",
    r"Top Sites-journal",
    r"Shortcuts",
    r"Shortcuts-journal",
]

HISTORY_DIRS = [
    r"Thumbnails",
]

def clear_cache(profiles, text_widget=None):
    for p in profiles:
        for rel in CACHE_DIRS:
            remove_path(os.path.join(p, rel), text_widget=text_widget)

def clear_cookies(profiles, text_widget=None):
    for p in profiles:
        for rel in COOKIE_TARGETS:
            remove_path(os.path.join(p, rel), text_widget=text_widget)
        for rel in COOKIE_SITE_DATA_DIRS:
            remove_path(os.path.join(p, rel), text_widget=text_widget)

def clear_history(profiles, text_widget=None):
    for p in profiles:
        for rel in HISTORY_TARGETS:
            remove_path(os.path.join(p, rel), text_widget=text_widget)
        for rel in HISTORY_DIRS:
            remove_path(os.path.join(p, rel), text_widget=text_widget)

# ---------- GUI ----------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Edge クリーンアップ (Python)")
        self.geometry("680x520")
        self.minsize(640, 480)

        # チェックボックス
        self.var_cache = tk.BooleanVar(value=True)
        self.var_cookies = tk.BooleanVar(value=False)
        self.var_history = tk.BooleanVar(value=False)

        top = ttk.Frame(self, padding=12)
        top.pack(fill="both", expand=True)

        lbl = ttk.Label(top, text="削除したい項目にチェックを入れて [実行] を押してください（Edgeは自動で終了します）")
        lbl.pack(anchor="w")

        chk_frame = ttk.Frame(top)
        chk_frame.pack(anchor="w", pady=(8, 8))
        ttk.Checkbutton(chk_frame, text="キャッシュ", variable=self.var_cache).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(chk_frame, text="Cookie（ログイン状態が失われます）", variable=self.var_cookies).grid(row=1, column=0, sticky="w")
        ttk.Checkbutton(chk_frame, text="閲覧履歴", variable=self.var_history).grid(row=2, column=0, sticky="w")

        warn = ttk.Label(top, text="※ 削除の信頼性のため、処理の最初に Edge を終了します。", foreground="#a33")
        warn.pack(anchor="w", pady=(0, 8))

        btn_frame = ttk.Frame(top)
        btn_frame.pack(anchor="w")
        self.btn_run = ttk.Button(btn_frame, text="実行", command=self.run_cleanup)
        self.btn_run.grid(row=0, column=0, padx=(0,8))
        ttk.Button(btn_frame, text="ログを開く", command=self.open_log).grid(row=0, column=1)
        ttk.Button(btn_frame, text="終了", command=self.destroy).grid(row=0, column=2, padx=(8,0))

        # ログテキスト
        self.txt = tk.Text(top, height=18, wrap="none")
        self.txt.configure(state="disabled")
        self.txt.pack(fill="both", expand=True, pady=(10,0))

        # スクロールバー
        sx = ttk.Scrollbar(top, orient="horizontal", command=self.txt.xview)
        sy = ttk.Scrollbar(top, orient="vertical", command=self.txt.yview)
        self.txt.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        sx.pack(fill="x")

        append_log(self.txt, "アプリ起動")

    def open_log(self):
        lp = log_path()
        if not os.path.exists(lp):
            messagebox.showinfo("ログ", "まだログはありません。実行すると作成されます。")
            return
        try:
            os.startfile(lp)  # Windows
        except Exception as e:
            messagebox.showerror("エラー", f"ログを開けませんでした: {e}")

    def run_cleanup(self):
        if not (self.var_cache.get() or self.var_cookies.get() or self.var_history.get()):
            messagebox.showinfo("情報", "何も選択されていません。チェックを入れてください。")
            return

        self.btn_run.configure(state="disabled")
        append_log(self.txt, "処理を開始します...")

        def worker():
            try:
                # 権限チェック（情報表示のみ）
                try:
                    import ctypes
                    is_admin = ctypes.windll.shell32.IsUserAnAdmin()
                except Exception:
                    is_admin = False
                if not is_admin:
                    append_log(self.txt, "注意: 管理者権限での実行を推奨します（一部のファイル削除に失敗する場合があります）。")

                stop_edge(self.txt)
                profiles = get_edge_profiles()
                if not profiles:
                    append_log(self.txt, "Edge のユーザーデータフォルダが見つかりませんでした。処理を終了します。")
                    return

                append_log(self.txt, "対象プロファイル: " + ", ".join([os.path.basename(p) for p in profiles]))

                if self.var_cache.get():
                    append_log(self.txt, "キャッシュ削除を開始...")
                    clear_cache(profiles, self.txt)
                if self.var_cookies.get():
                    append_log(self.txt, "Cookie削除を開始...")
                    clear_cookies(profiles, self.txt)
                if self.var_history.get():
                    append_log(self.txt, "閲覧履歴削除を開始...")
                    clear_history(profiles, self.txt)

                append_log(self.txt, "完了しました。必要に応じて Edge を再起動してください。")
            finally:
                self.btn_run.configure(state="normal")

        th = threading.Thread(target=worker, daemon=True)
        th.start()

if __name__ == "__main__":
    # DPI 感度を少し改善（Windows高DPI対策 / オプション）
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
    except Exception:
        pass

    # Tk テーマ調整（任意）
    app = App()
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass
    app.mainloop()
