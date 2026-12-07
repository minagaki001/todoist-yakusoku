# Todoist約束帳(使い方の説明)

AIに頼んだこと・AIが引き受けたことを、Todoist に「期限つきの約束」として残し、
AIが作業を始めるたびに期限超過・期限間近の約束を確かめ、証拠をつけて閉じるための、AI用スキルです。
Mac・Windows・Linux で動きます。常駐プログラムや通知の仕組みは使いません。無料で配っています。

- 約束を書く(期限・担当・発生日時つき)
- 約束を見る(期限超過は目立たせる)
- 期限超過・期限間近だけを見る(`due`。AIが作業を始めるときに実行する)
- 証拠コメントを書いてから閉じる(証拠が空だと閉じない)

## 用意するもの

- Claude Code または Codex など、スキル(SKILL.md)を読めるAI
- Todoist のアカウント(無料プランで動く想定ですが、コメントとラベルの自動作成は未確認です。下の「確かめたこと」を見てください)
- Python 3(Mac/Linux: ターミナルで `python3 --version`、Windows: PowerShell で `python --version` と打って数字が出ればOK)

以下、コマンドは Mac/Linux(ターミナル)と Windows(PowerShell)を並べて書きます。
Windows の `python` は、Macで `python3` と打つものと同じです。

## 1. スキルを入れる

zipを展開してできた `todoist-yakusoku` フォルダを、お使いのAIがスキルを読む場所に置きます。
Claude Code の例は次のとおりです。

Mac/Linux:

    mkdir -p ~/.claude/skills
    cp -R todoist-yakusoku ~/.claude/skills/

Windows(PowerShell):

    New-Item -ItemType Directory -Force "$HOME\.claude\skills"
    Copy-Item -Recurse todoist-yakusoku "$HOME\.claude\skills\"

## 2. 部品を入れる

Mac/Linux:

    python3 -m pip install --user todoist-api-python

Windows(PowerShell):

    python -m pip install --user todoist-api-python

「externally-managed-environment」と出るときは、末尾に `--break-system-packages` を足して、もう一度打ちます。

## 3. トークンを用意する

トークンは、Todoist にあなたの代わりに書き込むための合言葉です。他の人に見せないでください。

1. Todoist のアプリまたはWebを開く
2. 設定 → 連携機能 → デベロッパー → 「APIトークン」をコピーする
3. 次のどちらかの方法で渡す(`ここにトークン` の部分だけ貼り替える)

方法A: ファイルに置く(ずっと使う人向け)

Mac/Linux:

    mkdir -p ~/.todoist-yakusoku && chmod 700 ~/.todoist-yakusoku
    echo 'ここにトークン' > ~/.todoist-yakusoku/token
    chmod 600 ~/.todoist-yakusoku/token

`chmod 600` は「自分だけが読める」にする大事な一手です。権限が緩いと、このスキルは読み込みを断ります。

Windows(PowerShell):

    New-Item -ItemType Directory -Force "$HOME\.todoist-yakusoku"
    Set-Content -Path "$HOME\.todoist-yakusoku\token" -Value 'ここにトークン'

Windowsでは、ご自身のユーザーフォルダの中なので、権限の確認はしません(他の人と共用のPCでは置かないでください)。

方法B: 環境変数に入れる

Mac/Linux(そのターミナルの間だけ有効):

    export TODOIST_API_TOKEN='ここにトークン'

Windows(PowerShell。そのウィンドウの間だけ有効):

    $env:TODOIST_API_TOKEN = 'ここにトークン'

環境変数があれば、そちらが先に使われます。

## 4. はじめて使う

AIを開いて、こう頼みます。

- 「約束帳を準備して」(プロジェクト「AIの約束」を作ります)
- 「明日の18時までに見積もりを送る、という約束をTodoistに書いて」
- 「期限の約束を見せて」「期限が近い約束は?」
- 「見積もりの約束を、送ったメールの件名を証拠にして閉じて」

AIはこのスキルを読むと、作業を始めるときに `due` を実行して、期限超過・24時間以内の約束を最初に知らせます。

自分でコマンドを打つこともできます。スキルのフォルダの `scripts` で実行します(Windowsは `python3` を `python` にします)。

Mac/Linux:

    cd ~/.claude/skills/todoist-yakusoku/scripts
    python3 yakusoku.py init
    python3 yakusoku.py add "見積もりを送る" --due "2026-12-31 18:00" --owner 自分 --by 自分
    python3 yakusoku.py list
    python3 yakusoku.py due --within 24h
    python3 yakusoku.py close <id> --evidence "メール件名: お見積もりの件"

Windows(PowerShell):

    cd "$HOME\.claude\skills\todoist-yakusoku\scripts"
    python yakusoku.py init
    python yakusoku.py add "見積もりを送る" --due "2026-12-31 18:00" --owner 自分 --by 自分
    python yakusoku.py list
    python yakusoku.py due --within 24h
    python yakusoku.py close <id> --evidence "メール件名: お見積もりの件"

`due` の `--within` は `90m`(分)・`24h`(時間)・`3d`(日)の形です。期限超過は必ず出ます。
プロジェクト名を変えたいときは `yakusoku.py init --project "好きな名前"`(設定に保存されます)。

### Windowsで使う人へ(まとめ)

Windows では、Python 3 を入れ(python.org の入れ方で「Add python.exe to PATH」にチェック)、
PowerShell で上の「Windows」のコマンドをそのまま打てば動きます。コマンドは `python3` ではなく `python` と打ち、
トークンは方法A(`$HOME\.todoist-yakusoku\token`)か方法B(`$env:TODOIST_API_TOKEN`)のどちらかで渡します。
Macだけの部品(通知・常駐設定・権限の確認)は使っていません。日本語の表示が崩れるときは PowerShell で
`chcp 65001` を打ってから実行してください。

## やめる

スキルをやめるときは、`.claude/skills/todoist-yakusoku` フォルダと、ユーザーフォルダの `.todoist-yakusoku` フォルダを、
ご自身の手でゴミ箱へ入れます。(このスキルは、ファイルやTodoistの約束を自分では消しません)

## うまくいかないとき

| 表示 | 原因と対処 |
|---|---|
| トークンが見つかりません | 手順3をやり直す |
| 権限が緩すぎます(Mac/Linux) | `chmod 600 ~/.todoist-yakusoku/token` |
| todoist-api-python が入っていません | 手順2をやり直す |
| プロジェクトがありません | `yakusoku.py init` を実行する |
| 401 / 403 / Unauthorized | トークンが違う・期限切れです。手順3でトークンを作り直して保存し直す |
| 証拠コメントを書けませんでした | プランによってはコメントが使えません。約束は閉じずに残るので、Todoist の画面で確認する |
| 約束を書けませんでした(ラベル) | 担当ラベルを Todoist が作れない場合があります。画面で同じ名前のラベルを先に作る |

## 確かめたこと・確かめていないこと

- 確かめた: todoist-api-python 4.0.0 で、全コマンドの `--help`、日時・期限の書式チェック、トークンが表示されないこと。
- 確かめていない: 無料プランで、(1) 証拠コメントが書けるか、(2) 担当ラベルが自動で作られるか。実際の Todoist では未確認です。
  うまくいかないときは上の表のとおり案内が出ます。無料で使えるかは、お使いのアカウントで試して確かめてください。
- 動作確認は 4.0.0 だけです。3.x での確認はしていません(requirements は `>=3.0,<5`)。
- 日付だけの期限(時刻なし)は、その日の朝9時として扱います。

## ライセンス

MIT License です。自由に使い・配ってかまいません(無保証)。使っている部品 todoist-api-python は
Doist 社の MIT License です。詳しくは `LICENSE-NOTICE.md` をご覧ください。
