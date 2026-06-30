from pathlib import Path

# ==========================================
# 保存先設定
# ==========================================
# デフォルトの保存先パス。ここを書き換えるだけでアプリ全体に反映されます。
DEFAULT_DATA_DIR = Path(r"C:\path\to\save\records") # または共有サーバーのパス: Path(r"\\server\share\records")
# ==========================================
# AI (Llama-server) 設定
# ==========================================
AI_BASE_URL = "http://localhost:1234/v1"
AI_API_KEY = "lm-studio" #Llama.cppでもOllamaでも
AI_MODEL = "local-model"  # 必要に応じてモデル名を指定

# データベース設定
DB_PATH = Path(DEFAULT_DATA_DIR) / "webtips.db"

# 参考用JSONの読み込み元フォルダ Pathの変更でどこでもドアになる
REFERENCE_JSON_DIR = Path(__file__).parent / "参考json"

# ==========================================
# ファイル処理の共通設定
# ==========================================
# 画像拡張子 (プレビュー・AI解析対象)
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".bmp")

# 動画拡張子 (圧縮・再生対象)
VIDEO_EXTENSIONS = (".mp4", ".mov", ".avi", ".mkv")
