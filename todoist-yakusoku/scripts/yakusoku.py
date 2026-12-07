#!/usr/bin/env python3
"""Todoist約束帳: 約束を書く・見る・証拠をつけて閉じるコマンド。

使い方(scripts フォルダで実行。Windowsでは python3 を python に読み替える):
  python3 yakusoku.py init                          約束帳プロジェクトを作る(あれば何もしない)
  python3 yakusoku.py add "タスク名" --due "2026-12-31 18:00" --owner 自分 --by Claude
  python3 yakusoku.py list [--owner 自分] [--overdue] [--json]
  python3 yakusoku.py due [--within 24h]            期限超過と、期限が近い約束だけを出す(作業を始めるとき用)
  python3 yakusoku.py show <id>                     1件の詳細とコメント
  python3 yakusoku.py close <id> --evidence "証拠"  コメント「終了…」を書いてから完了

プロジェクト名は環境変数 YAKUSOKU_PROJECT か ~/.todoist-yakusoku/config.json の
project で変えられます(既定は「AIの約束」)。
"""
from __future__ import annotations

import argparse
import json
import sys

from yakusoku_common import (
    CONFIG_FILE,
    DEFAULT_PROJECT,
    YakusokuError,
    due_as_datetime,
    ensure_home_dir,
    find_project,
    fmt_dt,
    get_api,
    now_local,
    parse_local,
    parse_within,
    project_name,
    require_project,
)


def open_tasks(api, project):
    out = []
    for page in api.get_tasks(project_id=project.id):
        out.extend(page)
    return out


def cmd_init(args) -> int:
    api = get_api()
    name = args.project or project_name()
    p = find_project(api, name)
    if p is None:
        p = api.add_project(name)
        print(f"作成しました: プロジェクト「{name}」 id={p.id}")
    else:
        print(f"すでにあります: プロジェクト「{name}」 id={p.id}")
    if args.project:
        ensure_home_dir()
        CONFIG_FILE.write_text(json.dumps({"project": name}, ensure_ascii=False), encoding="utf-8")
        print(f"設定に保存しました: {CONFIG_FILE}")
    return 0


def cmd_add(args) -> int:
    api = get_api()
    project = require_project(api)
    title = args.title.strip()
    if not title:
        raise YakusokuError("タスク名が空です。")
    if not args.force:
        for t in open_tasks(api, project):
            if t.content.strip() == title:
                raise YakusokuError(
                    f"同じ名前の約束がすでにあります(id={t.id})。別の約束なら --force を付けてください。"
                )
    due = parse_local(args.due) if args.due else None
    desc_lines = [f"発生：{fmt_dt(now_local())}／書いた人：{args.by}"]
    if args.note:
        desc_lines.append(args.note)
    kwargs = dict(
        project_id=project.id,
        description="\n".join(desc_lines),
        labels=[args.owner],
    )
    if due is not None:
        kwargs["due_datetime"] = due
    try:
        task = api.add_task(title, **kwargs)
    except Exception as e:
        raise YakusokuError(
            f"約束を書けませんでした({type(e).__name__})。担当ラベル「{args.owner}」を Todoist が"
            "自動で作れない場合(無料プランのラベル上限など)があります。"
            "Todoist の画面で同じ名前のラベルを先に作ってから、もう一度試してください。") from e
    print(f"追加しました: id={task.id} 「{title}」 担当={args.owner}"
          + (f" 期限={fmt_dt(due)}" if due else " 期限なし"))
    return 0


def cmd_list(args) -> int:
    api = get_api()
    project = require_project(api)
    now = now_local()
    rows = []
    for t in open_tasks(api, project):
        due = due_as_datetime(t)
        if args.owner and args.owner not in (t.labels or []):
            continue
        overdue = bool(due and due < now)
        if args.overdue and not overdue:
            continue
        rows.append({
            "id": t.id,
            "content": t.content,
            "due": fmt_dt(due) if due else None,
            "owner": list(t.labels or []),
            "overdue": overdue,
            "description": (t.description or "").splitlines()[0] if t.description else "",
        })
    rows.sort(key=lambda r: (r["due"] is None, r["due"] or ""))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("開いている約束はありません。")
        return 0
    for r in rows:
        mark = "[期限超過] " if r["overdue"] else ""
        print(f"{mark}id={r['id']}  期限={r['due'] or 'なし'}  担当={','.join(r['owner']) or '-'}  {r['content']}")
    print(f"合計 {len(rows)} 件")
    return 0


def cmd_due(args) -> int:
    """期限超過と、今から --within 以内に期限が来る約束を、期限の早い順に出す。"""
    api = get_api()
    project = require_project(api)
    now = now_local()
    limit = now + parse_within(args.within)
    rows = []
    for t in open_tasks(api, project):
        due = due_as_datetime(t)
        if due is None or due > limit:
            continue
        rows.append((due, t))
    rows.sort(key=lambda x: x[0])
    if args.json:
        print(json.dumps([
            {"id": t.id, "content": t.content, "due": fmt_dt(d),
             "owner": list(t.labels or []), "overdue": d < now}
            for d, t in rows], ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print(f"期限超過・{args.within}以内の約束はありません。")
        return 0
    for d, t in rows:
        mark = "[期限超過] " if d < now else "[まもなく] "
        print(f"{mark}id={t.id}  期限={fmt_dt(d)}  担当={','.join(t.labels or []) or '-'}  {t.content}")
    print(f"合計 {len(rows)} 件(期限超過 {sum(1 for d, _ in rows if d < now)} 件)")
    return 0


def cmd_show(args) -> int:
    api = get_api()
    t = api.get_task(args.id)
    due = due_as_datetime(t)
    print(f"id={t.id}\n名前: {t.content}\n期限: {fmt_dt(due) if due else 'なし'}\n担当: {','.join(t.labels or [])}")
    print(f"説明:\n{t.description}")
    for page in api.get_comments(task_id=t.id):
        for c in page:
            print(f"コメント id={c.id}: {c.content}")
    return 0


def cmd_close(args) -> int:
    evidence = (args.evidence or "").strip()
    if not evidence:
        raise YakusokuError("証拠(--evidence)が空です。証拠なしでは閉じません。")
    api = get_api()
    t = api.get_task(args.id)
    text = f"終了：{fmt_dt(now_local())}／証拠：{evidence}"
    try:
        c = api.add_comment(text, task_id=t.id)
    except Exception as e:
        raise YakusokuError(
            f"証拠コメントを書けませんでした({type(e).__name__})。プランによってはコメントが使えない"
            "ことがあります。コメントが書けないので、この約束は閉じていません。"
            "Todoist の画面で確認してください。") from e
    print(f"コメントを書きました: comment id={c.id}  {text}")
    ok = api.complete_task(t.id)
    print(f"完了しました: task id={t.id} 結果={ok}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Todoist約束帳")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="約束帳プロジェクトを作る")
    p.add_argument("--project", help=f"プロジェクト名(既定: {DEFAULT_PROJECT})。指定すると設定に保存")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("add", help="約束を書く")
    p.add_argument("title")
    p.add_argument("--due", help="期限 'YYYY-MM-DD HH:MM'")
    p.add_argument("--owner", default="自分", help="担当(ラベル名)")
    p.add_argument("--by", default="Claude", help="書いた人")
    p.add_argument("--note", help="説明の2行目以降")
    p.add_argument("--force", action="store_true", help="同名があっても追加する")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="開いている約束を見る")
    p.add_argument("--owner")
    p.add_argument("--overdue", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("due", help="期限超過と期限が近い約束(作業開始時に実行)")
    p.add_argument("--within", default="24h", help="何時間以内か。90m / 24h / 3d(既定 24h)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_due)

    p = sub.add_parser("show", help="1件の詳細")
    p.add_argument("id")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("close", help="証拠コメントを書いて完了")
    p.add_argument("id")
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=cmd_close)

    for stream in (sys.stdout, sys.stderr):  # Windowsの文字化け・文字エラー対策
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = ap.parse_args(argv)
    try:
        return args.func(args)
    except YakusokuError as e:
        print(f"エラー: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # SDK・通信エラー
        print(f"Todoistとのやりとりに失敗しました: {type(e).__name__}: {e}", file=sys.stderr)
        code = getattr(getattr(e, "response", None), "status_code", None)
        text = str(e)
        if code in (401, 403) or "401" in text or "403" in text:
            print("トークンが違う・期限切れ・権限不足の可能性があります。"
                  "README の手順3でトークンを確かめ直してください(トークンは表示しません)。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
