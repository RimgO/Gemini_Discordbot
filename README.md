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

## Additional Items 

- Youtube URLs - Read's the transcript from a youtube video and you can ask a question about it
- PDF / TXT - PDF or TXT will be added into your prompt
- Web URL - It will scrape the text off a URL (As well as it can)

You can preprompt your request just like with images. If you just paste a URL and no context it default to the `SUMMERIZE_PROMPT` which is set to `Give me 5 Bullets about` feel free to change this in the code

Examples:
`Write me a tweet about {url}`
`What did they think of {youtubeVideo transcript}`

The system_prompt for Gemini Flash has been commented out just uncomment if you want to use it.


## Troubleshooting

### Common Errors

1. **`PrivilegedIntentsRequired` エラー:**
   ```
   discord.errors.PrivilegedIntentsRequired: Shard ID None is requesting privileged intents...
   ```
   **解決方法**: Discord Developer Portalで`MESSAGE CONTENT INTENT`を有効にしてください。

2. **`SyntaxWarning: invalid escape sequence` 警告:**
   - これは修正済みですが、正規表現でraw string（`r''`）を使用することで解決されました。

3. **環境変数が読み込まれない:**
   - `.env`ファイルが存在し、正しい形式で記載されているか確認
   - `DISCORD_BOT_TOKEN`と`GOOGLE_AI_KEY`が正しく設定されているか確認

## Development

Feel free to fork the project and customize it according to your needs. Make sure to follow the guidelines set by Discord and Google for bot development and API usage.

## Limitations

Web Urls: 
- Google docs URLs don't parse correctly
- Some URLs will not parse correctly 
Youtube Videos
- Transcripts of age restricted or other block content cannot be read
