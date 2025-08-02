# Gemini Discord Bot

 Discord bot that leverages the power of Google's Gemini-Pro API to interact with users in both text and image formats. It processes messages and images sent to it, generating creative and engaging responses. 

# UPDATE

This Gemini bot now is running Gemini Flash 1.5, PDF's and text files are now supported along with parsing transcripts from youtube videos and scraping of text from URLs.

The original bot that just does text and images is under `GeminiSimple.py`, If you don't want the extra capabilities and want to make something new.

## Features

- **AI-Driven Text Responses:** Gemini Bot can generate text responses to messages using Google's generative AI.
- **Image Processing:** The bot can also respond to images, combining text and visual inputs for a more engaging interaction. (Images should be under 2.5 Megs)
- **User Message History Management:** It maintains a history of user interactions via discordIDs, allowing for context-aware conversations.
- **Meeting Facilitation:** Complete meeting management system with templates, time tracking, note-taking, and AI-powered facilitation support.
- **Document Processing:** Supports PDFs, text files, and can extract transcripts from YouTube videos.
- **Web Scraping:** Can extract and summarize content from web URLs.
- **Customizable Settings:** Users can adjust various parameters like message history length and AI response settings.

## Setup

### Requirements

- aiohttp
- discord.py
- google-generativeai
- python-dotenv
- youtube-transcript-api (youtube transcript)
- PyMuPDF (PDF reading)
- requests
- beautifulsoup4 (scraping)
- audioop-lts (only required for Python 3.13 or newer - skip if using older Python versions)

  Recently updated to use Google Flash 1.5 you may need to update your python package

  ```
  pip install --upgrade google-generativeai

  ```


### Installation

1. Clone the repository to your local machine.
2. **Activate the virtual environment (Python 3.13.1):**
   ```bash
   source .venv/bin/activate
   ```
   または、直接仮想環境のPythonを使用：
   ```bash
   .venv/bin/python -m pip install -U -r requirements.txt
   ```
3. Install the required Python libraries:
   ```bash
   pip install -U -r requirements.txt
   ```
The bot will start listening to messages in your Discord server. It responds to direct mentions or direct messages.

## Configuration

### Discord Bot Setup

1. **Discord Developer Portalでbotを作成:**
   - https://discord.com/developers/applications/ にアクセス
   - 新しいアプリケーションを作成
   - 「Bot」セクションで以下を設定：
     - **`MESSAGE CONTENT INTENT`を有効にする** ←これは必須です
     - Tokenをコピーして保存
   
   **重要**: `MESSAGE CONTENT INTENT`を有効にしないと以下のエラーが発生します：
   ```
   discord.errors.PrivilegedIntentsRequired: Shard ID None is requesting privileged intents...
   ```

2. **Botをサーバーに招待:**
   - 「OAuth2」→「URL Generator」
   - SCOPESで「bot」を選択
   - BOT PERMISSIONSで必要な権限を選択：
     - Send Messages
     - Read Message History
     - Use Slash Commands
     - Attach Files
   - 生成されたURLからbotをサーバーに招待

2. **環境変数ファイルの作成:**
   ```bash
   cp .env.example .env
   ```

3. **`.env`ファイルを編集して以下の値を設定:**

- `DISCORD_BOT_TOKEN`: Discord Developer Portalで取得したボットトークン
- `GOOGLE_AI_KEY`: Google AI API キー（https://makersuite.google.com/ で取得）
- `MAX_HISTORY`: ユーザーごとの履歴保持メッセージ数（0で履歴無効）

3. Run `GeminiDiscordBot.py`:
   ```bash
   # 仮想環境をアクティベートしてから実行
   source .venv/bin/activate
   python GeminiDiscordBot.py
   ```
   または、直接実行：
   ```bash
   .venv/bin/python GeminiDiscordBot.py
   ```


## Commands

### Basic Commands
- **Mention or DM the bot to activate:** History only works on pure text input
- **Send an Image:** The bot will respond with an AI-generated interpretation or related content.
- **Type 'RESET' or CLEAN :** Clears the message history for the user.

### Meeting Facilitation Commands
- **`!meeting help`** - Show all meeting commands and features
- **`!meeting start [template]`** - Start a new meeting with optional template
- **`!meeting end`** - End the current meeting and generate summary
- **`!meeting next`** - Move to the next agenda item
- **`!meeting note <content>`** - Add a note to the meeting minutes
- **`!meeting action <content>`** - Add an action item (mention users to assign)
- **`!meeting status`** - Show current meeting progress
- **`!meeting templates`** - List available meeting templates

### Available Meeting Templates
- **`daily_standup`** - Daily standup meeting (15 min)
- **`weekly_review`** - Weekly review meeting (60 min)
- **`brainstorming`** - Brainstorming session (45 min)
- **`retrospective`** - Sprint retrospective (90 min)
- **`custom`** - Custom meeting with your own agenda

## 🎯 Discord上での使用例

### 基本的なAI会話の例

```
# Discordチャンネルでの操作例

ユーザー: @GeminiBot こんにちは！今日の天気はどうですか？
🤖 GeminiBot: こんにちは！申し訳ございませんが、私はリアルタイムの天気情報を取得できません...

ユーザー: @GeminiBot RESET
🤖 GeminiBot: 🧼 History Reset for user: ユーザー名

# 画像アップロード
ユーザー: @GeminiBot この画像について説明して
[image.png アップロード]
🎨 (リアクション追加)
🤖 GeminiBot: この画像は...
```

### 📋 会議ファシリテーション機能の完全な使用例

#### 1. 会議テンプレートの確認
```
ユーザー: !meeting templates

🤖 GeminiBot: 
📋 会議テンプレート一覧
以下のテンプレートが利用できます

デイリースタンドアップ (daily_standup)
⏱️ 15分
• 昨日やったこと
• 今日やること  
• 困っていること/ブロッカー

週次レビュー (weekly_review)
⏱️ 60分
• 先週の成果
• 今週の目標
• 課題と改善点
• 来週の計画

使用方法
!meeting start <テンプレート名> で開始
例: !meeting start daily_standup
```

#### 2. デイリースタンドアップ会議の開始
```
ユーザー: !meeting start daily_standup

🤖 GeminiBot:
🎯 会議開始
デイリースタンドアップ を開始しました！

予定時間: 15分
参加者: 1名
現在の議題: 昨日やったこと

本日の議題:
1. 昨日やったこと
2. 今日やること
3. 困っていること/ブロッカー

利用可能なコマンド:
!meeting next - 次の議題へ
!meeting note <内容> - ノート追加
!meeting action <内容> - アクション追加
!meeting status - 進行状況
!meeting end - 会議終了
```

#### 3. 会議中の議事録作成
```
田中さん: 昨日はユーザー認証機能の実装を完了しました

ユーザー: !meeting note 田中さん: ユーザー認証機能の実装完了

🤖 GeminiBot: 
📝 (リアクション追加)
✅ ノートを追加しました: 田中さん: ユーザー認証機能の実装完了

佐藤さん: 今日はテストケースを作成予定です

ユーザー: !meeting note 佐藤さん: 今日はテストケース作成予定
```

#### 4. アクションアイテムの追加
```
ユーザー: !meeting action データベース設計の見直し @田中さん

🤖 GeminiBot:
✅ (リアクション追加)  
📋 アクションアイテムを追加しました: データベース設計の見直し (担当: 田中)

ユーザー: !meeting action コードレビューの実施

🤖 GeminiBot:
✅ (リアクション追加)
📋 アクションアイテムを追加しました: コードレビューの実施
```

#### 5. 次の議題への進行
```
ユーザー: !meeting next

🤖 GeminiBot:
📋 次の議題
今日やること

進捗: 2/3
経過時間: 8分  
残り時間: 約7分

💡 AI進行サポート:
今日やることについて効果的な進行方法：

1. **優先順位の明確化**: 各メンバーが今日取り組む最重要タスクを1つずつ共有
2. **時間の見積もり**: タスクにかかる予想時間を述べてもらい、現実的な計画か確認
3. **依存関係の確認**: 他のメンバーとの作業の連携や依存関係がないか質問

質問例:
- 「今日の最優先タスクは何ですか？」
- 「そのタスクの完了予定時刻は？」
- 「他のメンバーからのサポートが必要な部分はありますか？」
```

#### 6. 会議状況の確認
```
ユーザー: !meeting status

🤖 GeminiBot:
📊 会議進行状況
デイリースタンドアップ

経過時間: 12分
残り時間: 約3分
参加者数: 4名
現在の議題: 困っていること/ブロッカー
進捗: 3/3
ノート数: 5件
アクション数: 2件
```

#### 7. 会議の終了とサマリー生成
```
ユーザー: !meeting end

🤖 GeminiBot:
🏁 会議終了
デイリースタンドアップ が終了しました

所要時間: 14分
参加者数: 4名
議事録: 以下に詳細を送信します

# 会議サマリー: デイリースタンドアップ

**開始時間:** 2025-08-02 09:00
**所要時間:** 14分
**参加者:** 4名

## 議事メモ
- [09:02] 田中さん: ユーザー認証機能の実装完了
- [09:04] 佐藤さん: 今日はテストケース作成予定
- [09:06] 議題「昨日やったこと」完了
- [09:08] 山田さん: UI改善に取り組み予定
- [09:10] 議題「今日やること」完了
- [09:12] 鈴木さん: APIの性能問題で困っている
- [09:14] 議題「困っていること/ブロッカー」完了

## アクションアイテム
1. データベース設計の見直し (担当: 田中)
2. コードレビューの実施
```

### 🎨 Discord画面での実際の見た目

### Botの応答スタイル

会議開始時にBotが送信する埋め込み（Embed）メッセージは以下のように表示されます：

```
🤖 GeminiBot                                    今日 午前9:00

┌─────────────────────────────────────────┐
│ 🎯 会議開始                               │
│ デイリースタンドアップ を開始しました！        │
│                                         │
│ 予定時間          参加者                  │
│ 15分             1名                    │
│                                         │
│ 現在の議題                               │
│ 昨日やったこと                           │
│                                         │
│ 本日の議題                               │
│ 1. 昨日やったこと                        │
│ 2. 今日やること                          │
│ 3. 困っていること/ブロッカー               │
│                                         │
│ 利用可能なコマンド                        │
│ !meeting next - 次の議題へ               │
│ !meeting note <内容> - ノート追加         │
│ !meeting action <内容> - アクション追加    │
│ !meeting status - 進行状況              │
│ !meeting end - 会議終了                 │
└─────────────────────────────────────────┘
```

### リアクション機能の動作

Botは各操作に対して適切な絵文字リアクションを追加します：

- 💬 通常のAI会話
- 🎨 画像処理
- 🔗 URL処理  
- 📄 ファイル処理
- 📝 ノート追加
- ✅ アクション追加

### チャンネルでの会話の流れ例

```
一般チャンネル                             今日

👤 田中                                    午前9:00
!meeting start daily_standup

🤖 GeminiBot                              午前9:00  
[会議開始の埋め込みメッセージ]

👤 佐藤                                    午前9:01
昨日はログイン機能のバグ修正を完了しました

👤 田中                                    午前9:01
!meeting note 佐藤さん: ログイン機能のバグ修正完了
                                          📝

🤖 GeminiBot                              午前9:01
✅ ノートを追加しました: 佐藤さん: ログイン機能のバグ修正完了

👤 山田                                    午前9:02
今日はテストケースの作成に取り組みます

👤 田中                                    午前9:02
!meeting action テストケース作成状況の共有 @山田
                                          ✅

🤖 GeminiBot                              午前9:02
📋 アクションアイテムを追加しました: テストケース作成状況の共有 (担当: 山田)

👤 田中                                    午前9:03
!meeting next

🤖 GeminiBot                              午前9:03
[次の議題の埋め込みメッセージ + AI進行サポート]

👤 田中                                    午前9:08
!meeting status

🤖 GeminiBot                              午前9:08
[進行状況の埋め込みメッセージ]

👤 田中                                    午前9:15
!meeting end

🤖 GeminiBot                              午前9:15
[会議終了の埋め込みメッセージ]

🤖 GeminiBot                              午前9:15
# 会議サマリー: デイリースタンドアップ
[詳細な議事録テキスト]
```

このように、Discord上で直感的に会議を進行でき、リアルタイムで議事録が作成されていきます。