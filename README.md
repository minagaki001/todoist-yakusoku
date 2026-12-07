# Todoist約束帳（todoist-yakusoku）

AIに頼んだこと・AIが引き受けたことを、Todoist に「期限つきの約束」として残すための、AI用スキルです。
AIが作業を始めるたびに、期限切れ・期限間近の約束を確かめ、証拠のコメントを書いてから閉じます。

- Claude Code や Codex など、スキル（SKILL.md）を読めるAIで使えます
- Mac・Windows・Linux で動きます（常駐プログラムや通知の仕組みは使いません）
- 無料です（MIT License）

## 中身

- `todoist-yakusoku/` … スキル本体（このフォルダをAIのスキル置き場にコピーします）
- `todoist-yakusoku/README.md` … 入れ方・使い方の説明（まずはここを読んでください）

## 入れ方（かんたん版）

1. このページの「Code」→「Download ZIP」でダウンロードして展開します（git が使える人は `git clone` でもかまいません）
2. 中の `todoist-yakusoku` フォルダを、お使いのAIがスキルを読む場所に置きます（Claude Code なら `~/.claude/skills/`）
3. 続きは [todoist-yakusoku/README.md](todoist-yakusoku/README.md) のとおりに進めます

## ライセンス

MIT License（[LICENSE](LICENSE)）。
Todoist の公式ライブラリ todoist-api-python（Doist 社、MIT License）を使いますが、このリポジトリには含まれていません。
「Todoist」は Doist 社の商標です。このスキルは Doist 社の公式製品ではありません。
