import streamlit as st
import json
import shutil
import platform
from pathlib import Path
from datetime import datetime
from config import DEFAULT_DATA_DIR, IMAGE_EXTENSIONS
from utils import collect_existing_tags, save_record_to_db, sanitize_filename

# ==========================================
# Streamlit UI - tips登録
# ==========================================
def show_tips_registration():
    st.title("tips登録")
    st.caption("社員番号・工事番号・部品番号付きでファイルを素早く登録できます")

    # メインサーバー/保存先設定の取得
    data_dir_path = st.session_state.get("data_dir", DEFAULT_DATA_DIR)
    data_dir = Path(data_dir_path)
    image_dir = data_dir / "images"

    # フォルダの自動作成
    try:
        image_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        st.error(f"保存先フォルダを作成できませんでした。パスを確認してください: {e}")
        return

    # ==========================================
    # 入力フォーム
    # ==========================================
    uploaded_file = st.file_uploader(
        "ファイルのアップロード",
        accept_multiple_files=False,
        help="登録したいファイルを選択またはドラッグ＆ドロップしてください"
    )

    title = st.text_input("タイトル")

    # 社員番号・工事番号・部品番号（横並び）
    col1, col2, col3 = st.columns(3)
    with col1:
        employee_id = st.text_input("社員番号")
    with col2:
        project_id = st.text_input("工事番号")
    with col3:
        part_id = st.text_input("部品番号")

    content = st.text_area("記録内容（目的やメモ）", height=200)

    # ==========================================
    # タグ入力（サジェスト機能付き）
    # ==========================================
    existing_tags = collect_existing_tags(data_dir)

    st.markdown("**タグ**")
    if existing_tags:
        selected_tags = st.multiselect(
            "過去に使用したタグから選択（複数選択可）",
            options=existing_tags
        )
    else:
        selected_tags = []
        st.caption("まだタグの履歴がありません")

    new_tags_input = st.text_input("新しいタグを追加（カンマ区切りで入力）")

    # 登録元PC名の表示
    st.caption(f"登録元PC: {platform.node()}")

    # ==========================================
    # 保存処理
    # ==========================================
    if st.button("保存", type="primary"):
        if not title or not content:
            st.warning("タイトルと内容は必須項目です。")
            return

        # タグ処理（選択タグ + 新規入力タグを統合）
        new_processed = (
            new_tags_input.strip()
            .replace("　", ",")
            .replace(" ", ",")
            .replace("、", ",")
            .replace("，", ",")
        )
        new_tags = [t.strip() for t in new_processed.split(",") if t.strip()]
        tags = list(dict.fromkeys(selected_tags + new_tags))

        # ==========================================
        # ファイル保存
        # ==========================================
        file_paths = []
        if uploaded_file:
            timestamp_str = datetime.now().strftime("%Y%m%d%H%M%S")
            ext = Path(uploaded_file.name).suffix

            safe_title = sanitize_filename(title)
            filename = f"{timestamp_str}_{safe_title}_0{ext}"
            image_path = image_dir / filename

            try:
                with image_path.open("wb") as f:
                    f.write(uploaded_file.getbuffer())
                file_paths.append(str(image_path).replace("\\", "/"))
            except Exception as e:
                st.error(f"ファイルの保存時にエラーが発生しました: {e}")

        # ==========================================
        # データベース保存
        # ==========================================
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

        details = {
            "employee_id": employee_id.strip(),
            "project_id": project_id.strip(),
            "part_id": part_id.strip(),
            "registered_pc": platform.node(),
        }
        if uploaded_file:
            details["original_filename"] = uploaded_file.name

        entry = {
            "source": "mobile",
            "title": title,
            "text": content,
            "tags": tags,
            "url": "",
            "file_path": file_paths,
            "created_at": timestamp,
            "details": details,
        }

        try:
            if save_record_to_db(entry):
                st.success("正常にデータベースへ登録されました！")
                st.balloons()

                if file_paths:
                    st.divider()
                    st.info(f"ファイルを保存しました: {Path(file_paths[0]).name}")
                    # 画像プレビュー
                    if file_paths[0].lower().endswith(IMAGE_EXTENSIONS):
                        st.image(file_paths[0], caption=Path(file_paths[0]).name, width=300)

                if st.button("続けて別の記録を登録する"):
                    st.rerun()
            else:
                st.error("データベースへの保存に失敗しました。")
        except Exception as e:
            st.error(f"データの保存時にエラーが発生しました: {e}")
