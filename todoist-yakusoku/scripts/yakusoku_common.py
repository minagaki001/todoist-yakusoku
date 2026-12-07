#!/usr/bin/env python3
"""Todoist約束帳: 共通部品(設定・トークン読み込み・Todoist接続)。

トークンは表示もログ出力もしません。
"""
from __future__ import annotations

import datetime
import json
import os
import pathlib
import stat

ENV_TOKEN = "TODOIST_API_TOKEN"
ENV_PROJECT = "YAKUSOKU_PROJECT"
DEFAULT_PROJECT = "AIの約束"

HOME_DIR = pathlib.Path.home() / ".todoist-yakusoku"
TOKEN_FILE = HOME_DIR / "token"
CONFIG_FILE = HOME_DIR / "config.json"


class YakusokuError(RuntimeError):
    """利用者に見せてよいエラー(メッセージにトークンは含めない)。"""


def ensure_home_dir() -> pathlib.Path:
    HOME_DIR.mkdir(mode=0o700, exist_ok=True)
    return HOME_DIR


def load_token() -> str:
    """環境変数 TODOIST_API_TOKEN、なければ ~/.todoist-yakusoku/token から読む。"""
    value = os.environ.get(ENV_TOKEN, "").strip()
    if value:
        return value
    if TOKEN_FILE.exists():
        # 権限の確認は Mac/Linux だけ。Windows では権限の形が違うので確認しない
        if os.name != "nt":
            mode = stat.S_IMODE(TOKEN_FILE.stat().st_mode)
            if mode & 0o077:
                raise YakusokuError(
                    f"トークンファイル {TOKEN_FILE} の権限が緩すぎます({oct(mode)})。"
                    f" 次のコマンドで自分だけが読める状態にしてください: chmod 600 {TOKEN_FILE}"
                )
        text = TOKEN_FILE.read_text(encoding="utf-8").strip()
        if text.startswith(f"{ENV_TOKEN}="):
            text = text.split("=", 1)[1].strip()
        if text:
            return text
    raise YakusokuError(
        "Todoistのトークンが見つかりません。環境変数 TODOIST_API_TOKEN に入れるか、"
        f" {TOKEN_FILE} に1行で書いてください(Mac/Linuxでは chmod 600 も。詳しくは README.md)。"
    )


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except ValueError:
            raise YakusokuError(f"{CONFIG_FILE} がJSONとして読めません。")
    return {}


def project_name() -> str:
    """プロジェクト名: 環境変数 > 設定ファイル > 既定「AIの約束」。"""
    return (
        os.environ.get(ENV_PROJECT, "").strip()
        or str(load_config().get("project", "")).strip()
        or DEFAULT_PROJECT
    )


def get_api():
    try:
        from todoist_api_python.api import TodoistAPI
    except ImportError:
        raise YakusokuError(
            "todoist-api-python が入っていません。"
            " python -m pip install --user todoist-api-python を実行してください"
            "(Macで python3 の場合は python3 -m pip install ...。"
            "「externally-managed」というエラーが出たら --break-system-packages を付けるか、仮想環境を使います)。"
        )
    return TodoistAPI(load_token())


def find_project(api, name: str | None = None):
    """名前が完全一致するプロジェクトを返す。なければ None。"""
    name = name or project_name()
    for page in api.get_projects():
        for p in page:
            if p.name == name:
                return p
    return None


def require_project(api, name: str | None = None):
    p = find_project(api, name)
    if p is None:
        raise YakusokuError(
            f"プロジェクト「{name or project_name()}」がTodoistにありません。"
            " 先に yakusoku.py init を実行してください。"
        )
    return p


def now_local() -> datetime.datetime:
    return datetime.datetime.now().astimezone()


def fmt_dt(dt: datetime.datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M")


def parse_local(text: str) -> datetime.datetime:
    """'YYYY-MM-DD HH:MM'(自分の時計)を、タイムゾーン付き日時にする。"""
    text = text.strip().replace("T", " ")
    try:
        naive = datetime.datetime.strptime(text, "%Y-%m-%d %H:%M")
    except ValueError:
        raise YakusokuError("日時は 'YYYY-MM-DD HH:MM' の形で書いてください(例: 2026-12-31 18:00)")
    return naive.astimezone()


def due_as_datetime(task) -> datetime.datetime | None:
    """タスクの期限を、タイムゾーン付き日時にして返す。期限なしは None。
    日付だけの期限は、その日の朝9時として扱う。"""
    due = getattr(task, "due", None)
    if due is None:
        return None
    d = due.date
    if isinstance(d, datetime.datetime):
        return d.astimezone()
    if isinstance(d, datetime.date):
        return datetime.datetime(d.year, d.month, d.day, 9, 0).astimezone()
    if isinstance(d, str):
        try:
            parsed = datetime.datetime.fromisoformat(d.replace("Z", "+00:00"))
            return parsed.astimezone()
        except ValueError:
            return None
    return None


def parse_within(text: str) -> datetime.timedelta:
    """'90m' '24h' '3d' を時間の長さにする。"""
    t = text.strip().lower()
    units = {"m": "minutes", "h": "hours", "d": "days"}
    if len(t) < 2 or t[-1] not in units or not t[:-1].isdigit():
        raise YakusokuError("--within は 90m / 24h / 3d の形で書いてください。")
    return datetime.timedelta(**{units[t[-1]]: int(t[:-1])})
