import sqlite3
import json
import sys
import shutil
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from datetime import datetime
import platform

# ==========================================
# 共有設定 (config.py から読み込み)
# ==========================================
try:
    # webtipstools フォルダ内から起動された場合
    sys.path.insert(0, str(Path(__file__).parent))
    from config import DB_PATH
    from utils import sanitize_filename
    # 相対パスの場合、スクリプトの位置を基準にした絶対パスに変換
    if not DB_PATH.is_absolute():
        DB_PATH = (Path(__file__).parent / DB_PATH).resolve()
except ImportError:
    # フォールバック: config.py が見つからない場合
    DB_PATH = Path(__file__).parent.parent / "database" / "webtips.db"

# 画像保存先ディレクトリ
IMAGE_DIR = DB_PATH.parent / "images"

# ==========================================
# データベース保存処理
# ==========================================
def save_to_sqlite(entry_data):
    """Web版のSQLiteデータベースに直接保存する"""
    try:
        # フォルダの自動作成
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(str(DB_PATH), timeout=10)

        # テーブルが存在しない場合は作成
        conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                title TEXT,
                content TEXT,
                tags TEXT,
                url TEXT,
                file_path TEXT,
                created_at TEXT,
                details TEXT
            )
        """)

        # タグの整形 (カンマ区切り)
        tags_str = ",".join(entry_data.get("tags", []))

        # ファイルのコピーとパス登録
        copied_paths = []
        original_path = entry_data.get("file_path", "")
        if original_path and Path(original_path).exists():
            src = Path(original_path)
            timestamp_str = datetime.now().strftime("%Y%m%d%H%M%S")
            safe_title = sanitize_filename(entry_data.get("title", "notitle"))
            dest_name = f"{timestamp_str}_{safe_title}{src.suffix}"
            dest_path = IMAGE_DIR / dest_name
            shutil.copy2(str(src), str(dest_path))
            copied_paths.append(str(dest_path).replace("\\", "/"))

        file_paths_json = json.dumps(copied_paths, ensure_ascii=False)

        # PC名や社員番号などの詳細情報
        details = {
            "employee_id": entry_data.get("employee_id"),
            "project_id": entry_data.get("project_id"),
            "part_id": entry_data.get("part_id"),
            "registered_pc": platform.node(),
            "original_path": str(entry_data.get("file_path", ""))
        }
        details_json = json.dumps(details, ensure_ascii=False)

        query = """
            INSERT INTO records (source, title, content, tags, url, file_path, created_at, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        conn.execute(query, (
            "mobile",
            entry_data.get("title", "【PC登録】"),
            entry_data.get("text", ""),
            tags_str,
            "",
            file_paths_json,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            details_json
        ))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        messagebox.showerror("保存失敗", f"データベースへの保存に失敗しました。\n\nエラー: {e}")
        return False

# ==========================================
# GUI アプリ本体
# ==========================================
class App(tk.Tk):
    def __init__(self, file_path=None):
        super().__init__()
        self.file_path = Path(file_path) if file_path else None

        self.title("TipsTools - クイック登録 (SQLite版)")
        self.geometry("700x520")

        self.default_font = ("Meiryo", 12)
        self.label_font = ("Meiryo", 12, "bold")
        self.columnconfigure(1, weight=1)

        # 1. タイトル
        tk.Label(self, text="タイトル:", font=self.label_font).grid(row=0, column=0, padx=(10, 2), pady=10, sticky="w")
        self.title_entry = tk.Entry(self, font=self.default_font)
        if self.file_path:
            self.title_entry.insert(0, f"【ここにタイトルを入力】 {self.file_path.name}")
        else:
            self.title_entry.insert(0, "【ここにタイトルを入力】")
        self.title_entry.grid(row=0, column=1, padx=(0, 10), pady=10, sticky="we")

        # 2. 社員番号/工事番号/部品番号
        id_frame = tk.Frame(self)
        id_frame.grid(row=1, column=0, columnspan=2, sticky="we", padx=10)

        tk.Label(id_frame, text="社員番号:", font=self.label_font).pack(side=tk.LEFT)
        self.emp_entry = tk.Entry(id_frame, width=8, font=self.default_font)
        self.emp_entry.pack(side=tk.LEFT, padx=(2, 10))

        tk.Label(id_frame, text="工事番号:", font=self.label_font).pack(side=tk.LEFT)
        self.proj_entry = tk.Entry(id_frame, width=10, font=self.default_font)
        self.proj_entry.pack(side=tk.LEFT, padx=(2, 10))

        tk.Label(id_frame, text="部品番号:", font=self.label_font).pack(side=tk.LEFT)
        self.part_entry = tk.Entry(id_frame, width=12, font=self.default_font)
        self.part_entry.pack(side=tk.LEFT, padx=(2, 10))

        # 3. 記録内容
        tk.Label(self, text="記録内容 (目的やメモ):", font=self.label_font).grid(row=2, column=0, padx=10, pady=(10, 2), sticky="w")
        self.text_entry = tk.Text(self, height=8, font=self.default_font)
        self.text_entry.grid(row=3, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")
        self.rowconfigure(3, weight=1)

        # 4. タグ入力
        tk.Label(self, text="タグ (カンマ区切り):", font=self.label_font).grid(row=4, column=0, padx=(10, 2), pady=10, sticky="w")
        self.tag_entry = tk.Entry(self, font=self.default_font)
        self.tag_entry.grid(row=4, column=1, padx=(0, 10), pady=10, sticky="we")

        # 5. 対象ファイル (参照ボタン付き)
        tk.Label(self, text="ファイルパス:", font=self.label_font).grid(row=5, column=0, padx=(10, 2), pady=10, sticky="w")
        path_frame = tk.Frame(self)
        path_frame.grid(row=5, column=1, padx=(0, 10), pady=10, sticky="we")
        path_frame.columnconfigure(0, weight=1)

        self.path_entry = tk.Entry(path_frame, font=("Meiryo", 10), fg="blue")
        if self.file_path:
            self.path_entry.insert(0, str(self.file_path))
        self.path_entry.grid(row=0, column=0, sticky="we")

        self.browse_btn = tk.Button(path_frame, text="参照...", font=("Meiryo", 10), command=self.browse_file)
        self.browse_btn.grid(row=0, column=1, padx=(5, 0))

        # 6. 情報表示
        info_text = f"登録元PC: {platform.node()}　|　保存先DB: {DB_PATH.name}"
        tk.Label(self, text=info_text, font=("Meiryo", 10), fg="gray").grid(row=6, column=0, columnspan=2, padx=10, pady=2, sticky="w")

        # 7. ボタン
        btn_frame = tk.Frame(self)
        btn_frame.grid(row=7, column=0, columnspan=2, pady=20)

        self.save_btn = tk.Button(btn_frame, text="データベースに保存", bg="#2196F3", fg="white",
                                  font=("Meiryo", 12, "bold"), width=20, height=2, command=self.save_record)
        self.save_btn.pack(side=tk.LEFT, padx=10)

        tk.Button(btn_frame, text="キャンセル", width=10, height=2, command=self.destroy).pack(side=tk.LEFT, padx=10)

    def browse_file(self):
        """ファイル選択ダイアログを開く"""
        filepath = filedialog.askopenfilename(
            title="登録するファイルを選択",
            filetypes=[
                ("すべてのファイル", "*.*"),
                ("画像ファイル", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("PDFファイル", "*.pdf"),
                ("Excelファイル", "*.xlsx *.xls"),
                ("Wordファイル", "*.docx *.doc"),
                ("PowerPointファイル", "*.pptx *.ppt"),
                ("CSVファイル", "*.csv"),
                ("テキストファイル", "*.txt"),
                ("動画ファイル", "*.mp4 *.mov *.avi *.mkv"),
            ]
        )
        if filepath:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, filepath)

    def save_record(self):
        title = self.title_entry.get().strip()
        text = self.text_entry.get("1.0", tk.END).strip()
        current_path = self.path_entry.get().strip()

        if not text:
            messagebox.showwarning("警告", "内容を入力してください。")
            return

        # タグの分割処理
        tag_raw = self.tag_entry.get().strip().replace("　", ",").replace(" ", ",").replace("、",",")
        tags = [t.strip() for t in tag_raw.split(",") if t.strip()]

        entry = {
            "title": title,
            "employee_id": self.emp_entry.get().strip(),
            "project_id": self.proj_entry.get().strip(),
            "part_id": self.part_entry.get().strip(),
            "text": text,
            "tags": tags,
            "file_path": current_path
        }

        if save_to_sqlite(entry):
            messagebox.showinfo("成功", "データベースに保存しました！")
            self.destroy()

if __name__ == "__main__":
    if len(sys.argv) >= 2:
        # 「送る」メニューから起動された場合
        target = Path(sys.argv[1])
        if not target.exists():
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("エラー", f"ファイルがありません: {target}")
            sys.exit(1)
        app = App(file_path=target)
    else:
        # 直接起動された場合（ファイル選択なしで起動）
        app = App(file_path=None)

    app.mainloop()
