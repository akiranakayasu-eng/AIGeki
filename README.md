# AIGeki（朗読劇から始める AI 劇の研究）

日本語 | [English](#english)

戯曲から、AI で演技を自動生成できるかを研究する。朗読劇から始め、AI 演劇へ広げる（演劇の形は未定）。このリポジトリは、その最初の段階の朗読劇（旧名 roudokugeki）。

戯曲のテキストから、役ごとに VOICEVOX の声を割り当て、間を付けて朗読し、ブラウザで再生する。最終的には VRM のアバターで立ち稽古風の朗読劇にする（構成案は claude-shared-docs の `projects/tool-develop/rodoku-geki.md`）。

いまできること（段階 1・2 の最初の版）:

1. 戯曲のテキスト（青空文庫の txt など）を台本データ `script.json` にする（役名・台詞・ト書き・間）。
2. VOICEVOX で台詞ごとの音声と、時間の流れ `timeline.json`（各台詞の開始時刻・長さ・口パク用の母音の時刻）を作る。
3. `web/index.html` で、台詞とト書きを表示しながら順に再生する。台詞を押すとそこから再生。話している役の顔（イラスト）の口が母音に合わせて動く（VRM の口パクの試し）。
4. 台詞ごとに、その役の声のスタイル（ノーマル・怒り・ささやき など）を選び直せる。台詞はすべてのスタイルで合成してあるので、選ぶとすぐその声で鳴る。選んだ声はブラウザに残り、「選んだ声をコピー」で書き出せる。台詞には「夫001」のように役ごとの連番が付く。

## 動かし方

```sh
# 1. VOICEVOX ENGINE を起動（Docker。Mac なら VOICEVOX のアプリを起動するだけでも同じ http://localhost:50021 が使える）
docker run -d --name voicevox -p 50021:50021 voicevox/voicevox_engine:cpu-ubuntu22.04-latest

# 2. テキストを台本データにする（役名は推定されるが、--roles で渡すと確実）
python3 tools/parse_play.py 入力.txt plays/<id>/script.json --title 題 --author 作者 --source 出典URL --roles 夫,妻

# 3. script.json を手で直す（下の「台本データ」）。間を入れ直すときは
python3 tools/pauses.py plays/<id>/script.json --force

# 4. 音声と timeline.json を作る（変わった台詞だけ作り直す）
pip install requests
python3 tools/synthesize.py plays/<id>/script.json
# ENGINE を複数起動したときは --engine http://localhost:50021 --engine http://localhost:50022 のように並べると速い

# 5. ページを開く
python3 -m http.server 8000
# → http://localhost:8000/web/?play=<id>
```

作品:

- `plays/kamifusen/` … 岸田國士「紙風船」（青空文庫、図書カード https://www.aozora.gr.jp/cards/001154/card52082.html ）。`source.txt` は青空文庫のファイルのまま（Shift_JIS）。台詞 256、音声まで作ってある。`http://localhost:8000/web/?play=kamifusen`

旧仮名づかいの作品（青空文庫の新字旧仮名など）は、script.json に `"kana": "historical"` を入れると、`tools/yomi.py` が「行つて→行って」「いゝ→いい」「だらう→だろう」のように読みに直してから合成する（表示は元のまま）。規則で直らない台詞は、その event に `"read": "読み"` を書く。`python3 tools/yomi.py plays/<id>/script.json` で読みの一覧を確かめられる。

本文の役名に誤記があるときは `--alias 奏=妻` のように読み替える（紙風船に 1 か所ある）。

## 台本データ（script.json）

- `roles[].look`: 顔のイラスト（`man` / `woman`）。
- `roles[].voice`: `speaker`（VOICEVOX の style id）、`styles`（スタイル名 → style id。台詞はここにある全スタイルで合成する）、`emotion_styles`（感情 → 初めに使うスタイル名）、`speedScale`・`pitchScale`・`intonationScale`・`volumeScale`。
- `narrator.voice`: ト書きを読む声。`read_directions: false` でト書きを読まない。
- `events[]`: `type` は `line`（台詞）か `direction`（ト書き）。
  - `emotion`: calm / happy / sad / angry / soft など。`emotion_styles` で初めのスタイルを決める。
  - `style`: その台詞で初めに使うスタイル名（`emotion` より優先）。
  - `pause_before_ms`: その前の間。`tools/pauses.py` が初期値を入れる（人が直した値は `--force` を付けない限り残る）。
  - `silent: true`: 読まずに間だけ取るト書き（「間。」「――幕――」、人物表）。
  - `inline: true`: 台詞の中の（　）から分けたト書き。読まない。
  - `actions`: 段階 2（VRM の立ち稽古）で使う立ち位置と動き（`set` / `move` / `gesture`）。`plays/<id>/stage.json` に手で書き、`python3 tools/stage.py plays/<id>` で script.json と timeline.json に入れる。座標は m（x は中央が 0 で客席から見て右が正、z は奥の壁が 0 で客席側が正、yaw は 0 で客席向き）。

### 立ち稽古の再生ページ（試作）

`http://localhost:8000/web/stage.html?play=kamifusen` は、役の立ち位置と動きを 3D の舞台で再生する（three.js と three-vrm を CDN から読む）。VRM は `?vrm_r1=<URL>&vrm_r2=<URL>`（両役同じなら `?vrm=<URL>`）で指定する。指定が無いと開発用の仮のモデル（pixiv の VRM1 サンプル。再配布・改変可、クレジット不要）が出る。`?vrm=none` で人形。座る・しゃがむ・腕を下ろす姿勢と、聞き手が話者の方へ首と頭を向ける動きは入っている。身振り（`gesture`）は次の段階。

### 間の初期値（ms）

| 場面 | 間 |
|---|---|
| 同じ役の続き | 200 |
| 話者の交代 | 400 |
| ト書きの「間」 | 1500 |
| 「長い間」「沈黙」「しばらく」 | 3000 |
| 場の変わり目・幕 | 3000 |
| 感情が前の台詞から変わる | +300 |
| 台詞の中の「……」「――」 | 600（台詞を分けて無音を入れる） |

## 権利

- 公開するのは著作権の切れた戯曲か、許可を得た戯曲だけ。
- VOICEVOX の声は話者ごとの規約に従い、クレジットを出す（`script.json` の `credits`、ページの下に表示）。

## クレジットと声の規約

音声は VOICEVOX で合成している。使った話者のクレジット:

- 紙風船: `VOICEVOX:中部つるぎ`、`VOICEVOX:暁記ミタマ`、`VOICEVOX:No.7`（ト書き）

話者ごとの規約（`plays/*/voices.md` に要点）に従う。注意:

- もち子さんは、音声作品・音声素材・ゲーム作品等を除いて使える。このリポジトリの公開が「音声作品」に当たるかは未確認。
- No.7 は非商用のみ。
- 規約の詳細ページ（話者ごとの配布元）の本文は、まだ読めていない。再利用する人は、自分で規約を確認すること。
- 紙風船の本文は青空文庫から（`plays/kamifusen/source.txt`）。

---

## English

**AIGeki: research on AI theatre, starting with staged readings.** We study whether acting can be generated automatically from a play script with AI. We start with staged readings (roudokugeki) and then widen to AI theatre (its final form is undecided). This repository is the first stage, the staged reading (formerly named `roudokugeki`).

From a play's text, it assigns a VOICEVOX voice to each role, reads it aloud with pauses, and plays it in the browser. The goal is a rehearsal-style reading with VRM avatars (see `projects/tool-develop/rodoku-geki.md` in claude-shared-docs for the plan).

What works now (first version of stages 1-2):

1. Turn play text (e.g. an Aozora Bunko txt) into script data `script.json` (roles, lines, stage directions, pauses).
2. With VOICEVOX, generate audio per line and a `timeline.json` (start time and length of each line, vowel times for lip sync).
3. `web/index.html` shows lines and directions and plays them in order. Click a line to play from there. The speaking role's face (illustration) moves its mouth with the vowels (a VRM lip-sync trial).
4. Per line, you can re-pick the role's voice style (normal, angry, whispering, ...). Every line is pre-synthesized in every style, so choosing one plays it immediately. Your choices are kept in the browser and can be exported with "Copy chosen voices". Lines carry per-role serial numbers such as "Husband 001".

### How to run

```sh
# 1. Start VOICEVOX ENGINE (Docker; on a Mac, just launching the VOICEVOX app gives the same http://localhost:50021)
docker run -d --name voicevox -p 50021:50021 voicevox/voicevox_engine:cpu-ubuntu22.04-latest

# 2. Convert text to script data (role names are guessed; passing --roles makes it reliable)
python3 tools/parse_play.py input.txt plays/<id>/script.json --title TITLE --author AUTHOR --source SOURCE_URL --roles ROLE1,ROLE2

# 3. Edit script.json by hand (see "Script data" below). To regenerate pauses:
python3 tools/pauses.py plays/<id>/script.json --force

# 4. Generate audio and timeline.json (only changed lines are regenerated)
pip install requests
python3 tools/synthesize.py plays/<id>/script.json
# With several ENGINEs running, list them for speed: --engine http://localhost:50021 --engine http://localhost:50022

# 5. Open the page
python3 -m http.server 8000
# -> http://localhost:8000/web/?play=<id>
```

Works:

- `plays/kamifusen/`: "Kamifusen" (Paper Balloon) by Kishida Kunio (Aozora Bunko, [library card](https://www.aozora.gr.jp/cards/001154/card52082.html)). `source.txt` is the Aozora file as is (Shift_JIS). 256 lines, audio already generated. `http://localhost:8000/web/?play=kamifusen`

For works in historical kana orthography, put `"kana": "historical"` in script.json: `tools/yomi.py` rewrites the readings (e.g. "行つて" -> "行って") before synthesis while the display stays original. For lines the rules cannot fix, set `"read": "reading"` on the event. `python3 tools/yomi.py plays/<id>/script.json` lists the readings. If a role name is misspelled in the text, remap it with e.g. `--alias 奏=妻` (one place in Kamifusen).

### Script data (script.json)

- `roles[].look`: face illustration (`man` / `woman`).
- `roles[].voice`: `speaker` (VOICEVOX style id), `styles` (style name -> style id; every line is synthesized in all of these), `emotion_styles` (emotion -> initial style name), `speedScale`, `pitchScale`, `intonationScale`, `volumeScale`.
- `narrator.voice`: the voice that reads stage directions. `read_directions: false` skips them.
- `events[]`: `type` is `line` or `direction`.
  - `emotion`: calm / happy / sad / angry / soft, etc.; `emotion_styles` picks the initial style.
  - `style`: the style name to use first for this line (overrides `emotion`).
  - `pause_before_ms`: pause before it. `tools/pauses.py` fills defaults (hand-edited values are kept unless `--force`).
  - `silent: true`: a direction that only takes time without being read ("Pause.", "-- Curtain --", cast list).
  - `inline: true`: a direction split out of a parenthesis inside a line. Not read.
  - `actions`: positions and moves for stage 2 (VRM rehearsal): `set` / `move` / `gesture`. Write them by hand in `plays/<id>/stage.json` and run `python3 tools/stage.py plays/<id>` to put them into script.json and timeline.json. Coordinates are in metres (x: 0 at centre, positive to the audience's right; z: 0 at the back wall, positive towards the audience; yaw: 0 faces the audience).

### Rehearsal player (prototype)

`http://localhost:8000/web/stage.html?play=kamifusen` plays the roles' positions and moves on a 3D stage (three.js and three-vrm are loaded from a CDN). Give VRM models with `?vrm_r1=<URL>&vrm_r2=<URL>` (or `?vrm=<URL>` for both). Without them, a development stand-in model is shown (pixiv's VRM1 sample: redistribution and modification allowed, no credit needed); `?vrm=none` shows simple figures. Sitting, crouching and arms-down poses are in, and the listener turns neck and head toward the speaker. Gestures come in the next step.

Default pauses (ms): same role continues 200; speaker change 400; direction "pause" 1500; "long pause" / "silence" / "a while" 3000; scene change or curtain 3000; emotion changes from the previous line +300; "..." or "--" inside a line 600 (the line is split with silence).

### Rights

- Only plays whose copyright has expired, or that we have permission for, are published.
- VOICEVOX voices follow each speaker's terms and are credited (`credits` in script.json, shown at the bottom of the page).

### Credits and voice terms

Audio is synthesized with VOICEVOX. Credits for the speakers used: Kamifusen: `VOICEVOX:Chubu Tsurugi`, `VOICEVOX:Akatsuki Mitama`, `VOICEVOX:No.7` (stage directions).

Follow each speaker's terms (key points in `plays/*/voices.md`). Notes:

- Mochiko may be used except for audio works, audio materials and games. Whether publishing this repository counts as an "audio work" is unconfirmed.
- No.7 is non-commercial only.
- The detailed terms pages (each speaker's distributor) have not been fully read yet. If you reuse the voices, check the terms yourself.
- The text of Kamifusen comes from Aozora Bunko (`plays/kamifusen/source.txt`).
