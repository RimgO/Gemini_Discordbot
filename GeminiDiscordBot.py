import discord
import google.generativeai as genai
from discord.ext import commands
from pathlib import Path
import aiohttp
import re
import os
import fitz  # PyMuPDF
import asyncio
import datetime
import json

#Web Scraping
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()
GOOGLE_AI_KEY = os.getenv("GOOGLE_AI_KEY")
DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
MAX_HISTORY = int(os.getenv("MAX_HISTORY"))

#Default Summary Prompt if you just shove a URL in
SUMMERIZE_PROMPT = "Give me 5 bullets about"

message_history = {}

# 会議管理用のデータ構造
meeting_sessions = {}  # チャンネルIDをキーとした会議セッション
meeting_templates = {
    "daily_standup": {
        "name": "デイリースタンドアップ",
        "duration": 15,
        "agenda": ["昨日やったこと", "今日やること", "困っていること/ブロッカー"]
    },
    "weekly_review": {
        "name": "週次レビュー",
        "duration": 60,
        "agenda": ["先週の成果", "今週の目標", "課題と改善点", "来週の計画"]
    },
    "brainstorming": {
        "name": "ブレインストーミング",
        "duration": 45,
        "agenda": ["テーマ確認", "アイデア出し", "アイデア整理", "次のアクション"]
    },
    "retrospective": {
        "name": "振り返り",
        "duration": 90,
        "agenda": ["Keep（良かったこと）", "Problem（問題だったこと）", "Try（次に試したいこと）"]
    }
}

class MeetingSession:
    def __init__(self, channel_id, meeting_type="custom", custom_agenda=None, duration=60):
        self.channel_id = channel_id
        self.meeting_type = meeting_type
        self.start_time = datetime.datetime.now()
        self.duration = duration  # 分
        self.current_agenda_index = 0
        self.participants = set()
        self.notes = []
        self.action_items = []
        self.is_active = True
        
        if meeting_type in meeting_templates:
            self.template = meeting_templates[meeting_type]
            self.agenda = self.template["agenda"].copy()
            self.duration = self.template["duration"]
            self.name = self.template["name"]
        else:
            self.agenda = custom_agenda or ["議題1", "議題2", "総括"]
            self.name = "カスタム会議"
    
    def add_participant(self, user_id):
        self.participants.add(user_id)
    
    def add_note(self, note):
        timestamp = datetime.datetime.now().strftime("%H:%M")
        self.notes.append(f"[{timestamp}] {note}")
    
    def add_action_item(self, item, assignee=None):
        action = {
            "item": item,
            "assignee": assignee,
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        self.action_items.append(action)
    
    def get_current_agenda(self):
        if self.current_agenda_index < len(self.agenda):
            return self.agenda[self.current_agenda_index]
        return None
    
    def next_agenda(self):
        self.current_agenda_index += 1
        return self.get_current_agenda()
    
    def get_elapsed_time(self):
        elapsed = datetime.datetime.now() - self.start_time
        return elapsed.total_seconds() / 60  # 分で返す
    
    def get_remaining_time(self):
        return max(0, self.duration - self.get_elapsed_time())
    
    def generate_summary(self):
        summary = f"# 会議サマリー: {self.name}\n\n"
        summary += f"**開始時間:** {self.start_time.strftime('%Y-%m-%d %H:%M')}\n"
        summary += f"**所要時間:** {int(self.get_elapsed_time())}分\n"
        summary += f"**参加者:** {len(self.participants)}名\n\n"
        
        if self.notes:
            summary += "## 議事メモ\n"
            for note in self.notes:
                summary += f"- {note}\n"
            summary += "\n"
        
        if self.action_items:
            summary += "## アクションアイテム\n"
            for i, action in enumerate(self.action_items, 1):
                assignee_text = f" (担当: {action['assignee']})" if action['assignee'] else ""
                summary += f"{i}. {action['item']}{assignee_text}\n"
            summary += "\n"
        
        return summary

#---------------------------------------------AI Configuration-------------------------------------------------

# Configure the generative AI model
genai.configure(api_key=GOOGLE_AI_KEY)
text_generation_config = {
    "temperature": 0.9,
    "top_p": 1,
    "top_k": 1,
    "max_output_tokens": 512,
}

safety_settings = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"}
]
#gemini-1.5-flash is going away in May 2025 So updating the model names 
gemini_model = genai.GenerativeModel(model_name="gemini-2.0-flash", generation_config=text_generation_config, safety_settings=safety_settings)

# Uncomment these if you want to use the system prompt but it's a bit weird
# gemini_system_prompt = ""
# gemini_model = genai.GenerativeModel(model_name="gemini-2.0-flash", generation_config=text_generation_config, safety_settings=safety_settings,system_instruction=gemini_system_prompt)

#---------------------------------------------Discord Code-------------------------------------------------
# Initialize Discord bot
# Using minimal intents to avoid privileged intents requirement
defaultIntents = discord.Intents.none()
defaultIntents.message_content = True
defaultIntents.guilds = True
defaultIntents.guild_messages = True
defaultIntents.dm_messages = True
bot = commands.Bot(command_prefix="!", intents=defaultIntents)

@bot.event
async def on_ready():
    print("----------------------------------------")
    print(f'Gemini Bot Logged in as {bot.user}')
    print("----------------------------------------")
    
@bot.event
async def on_message(message):
    #Start the coroutine
    asyncio.create_task(process_message(message))

#----This is now a coroutine for longer messages so it won't block the on_message thread
async def process_message(message):
    # Ignore messages sent by the bot or if mention everyone is used
    if message.author == bot.user or message.mention_everyone:
        return

    # 会議参加者の自動登録
    channel_id = message.channel.id
    if channel_id in meeting_sessions and meeting_sessions[channel_id].is_active:
        meeting_sessions[channel_id].add_participant(message.author.id)

    # Check if the bot is mentioned or the message is a DM
    if bot.user.mentioned_in(message) or isinstance(message.channel, discord.DMChannel):
        # Start Typing to seem like something happened
        cleaned_text = clean_discord_message(message.content)
        async with message.channel.typing():
            # Check for image attachments
            if message.attachments:
                # Currently no chat history for images
                for attachment in message.attachments:
                    print(f"New Image Message FROM: {message.author.name} : {cleaned_text}")
                    # these are the only image extensions it currently accepts
                    if any(attachment.filename.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp']):
                        print("Processing Image")
                        await message.add_reaction('🎨')
                        async with aiohttp.ClientSession() as session:
                            async with session.get(attachment.url) as resp:
                                if resp.status != 200:
                                    await message.channel.send('Unable to download the image.')
                                    return
                                image_data = await resp.read()
                                response_text = await generate_response_with_image_and_text(image_data, cleaned_text)
                                await split_and_send_messages(message, response_text, 1700)
                                return
                    else:
                        print(f"New Text Message FROM: {message.author.name} : {cleaned_text}")
                        await ProcessAttachments(message, cleaned_text)
                        return
            # Not an Image, check for text responses
            else:
                print(f"New Message Message FROM: {message.author.name} : {cleaned_text}")
                # Check for Reset or Clean keyword
                if "RESET" in cleaned_text or "CLEAN" in cleaned_text:
                    # End back message
                    if message.author.id in message_history:
                        del message_history[message.author.id]
                    await message.channel.send("🧼 History Reset for user: " + str(message.author.name))
                    return
                
                # 会議関連のコマンドをチェック
                if await handle_meeting_commands(message, cleaned_text):
                    return
                
                # Check for URLs
                if extract_url(cleaned_text) is not None:
                    await message.add_reaction('🔗')
                    print(f"Got URL: {extract_url(cleaned_text)}")
                    response_text = await ProcessURL(cleaned_text)
                    await split_and_send_messages(message, response_text, 1700)
                    return
                # Check if history is disabled, just send response
                await message.add_reaction('💬')
                if MAX_HISTORY == 0:
                    response_text = await generate_response_with_text(cleaned_text)
                    # Add AI response to history
                    await split_and_send_messages(message, response_text, 1700)
                    return
                # Add user's question to history
                update_message_history(message.author.id, cleaned_text)
                response_text = await generate_response_with_text(get_formatted_message_history(message.author.id))
                # Add AI response to history
                update_message_history(message.author.id, response_text)
                # Split the Message so discord does not get upset
                await split_and_send_messages(message, response_text, 1700)


       
#---------------------------------------------会議ファシリテーション機能-------------------------------------------------

async def handle_meeting_commands(message, cleaned_text):
    """会議関連のコマンドを処理する"""
    channel_id = message.channel.id
    
    # 会議開始コマンド
    if cleaned_text.startswith("!meeting start"):
        parts = cleaned_text.split()
        meeting_type = "custom"
        if len(parts) > 2:
            meeting_type = parts[2]
        
        if channel_id in meeting_sessions and meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ このチャンネルで既に会議が進行中です。")
            return True
        
        await start_meeting(message, meeting_type)
        return True
    
    # 会議終了コマンド
    elif cleaned_text.startswith("!meeting end"):
        if channel_id not in meeting_sessions or not meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ 進行中の会議がありません。")
            return True
        
        await end_meeting(message)
        return True
    
    # 議題進行コマンド
    elif cleaned_text.startswith("!meeting next"):
        if channel_id not in meeting_sessions or not meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ 進行中の会議がありません。")
            return True
        
        await next_agenda_item(message)
        return True
    
    # ノート追加コマンド
    elif cleaned_text.startswith("!meeting note"):
        if channel_id not in meeting_sessions or not meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ 進行中の会議がありません。")
            return True
        
        note_text = cleaned_text[13:].strip()  # "!meeting note " の後のテキスト
        if note_text:
            await add_meeting_note(message, note_text)
        else:
            await message.channel.send("❌ ノートの内容を入力してください。")
        return True
    
    # アクションアイテム追加コマンド
    elif cleaned_text.startswith("!meeting action"):
        if channel_id not in meeting_sessions or not meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ 進行中の会議がありません。")
            return True
        
        action_text = cleaned_text[15:].strip()  # "!meeting action " の後のテキスト
        if action_text:
            await add_action_item(message, action_text)
        else:
            await message.channel.send("❌ アクションアイテムの内容を入力してください。")
        return True
    
    # 会議状況確認コマンド
    elif cleaned_text.startswith("!meeting status"):
        if channel_id not in meeting_sessions or not meeting_sessions[channel_id].is_active:
            await message.channel.send("❌ 進行中の会議がありません。")
            return True
        
        await show_meeting_status(message)
        return True
    
    # 会議テンプレート一覧
    elif cleaned_text.startswith("!meeting templates"):
        await show_meeting_templates(message)
        return True
    
    # 会議ヘルプ
    elif cleaned_text.startswith("!meeting help"):
        await show_meeting_help(message)
        return True
    
    return False

async def start_meeting(message, meeting_type="custom"):
    """会議を開始する"""
    channel_id = message.channel.id
    
    if meeting_type not in meeting_templates and meeting_type != "custom":
        available_types = ", ".join(meeting_templates.keys())
        await message.channel.send(f"❌ 不明な会議タイプです。利用可能なタイプ: {available_types}, custom")
        return
    
    session = MeetingSession(channel_id, meeting_type)
    session.add_participant(message.author.id)
    meeting_sessions[channel_id] = session
    
    embed = discord.Embed(
        title="🎯 会議開始",
        description=f"**{session.name}** を開始しました！",
        color=0x00ff00
    )
    embed.add_field(name="予定時間", value=f"{session.duration}分", inline=True)
    embed.add_field(name="参加者", value=f"{len(session.participants)}名", inline=True)
    embed.add_field(name="現在の議題", value=session.get_current_agenda() or "なし", inline=False)
    
    if session.agenda:
        agenda_list = "\n".join([f"{i+1}. {item}" for i, item in enumerate(session.agenda)])
        embed.add_field(name="本日の議題", value=agenda_list, inline=False)
    
    embed.add_field(
        name="利用可能なコマンド",
        value="`!meeting next` - 次の議題へ\n`!meeting note <内容>` - ノート追加\n`!meeting action <内容>` - アクション追加\n`!meeting status` - 進行状況\n`!meeting end` - 会議終了",
        inline=False
    )
    
    await message.channel.send(embed=embed)

async def end_meeting(message):
    """会議を終了する"""
    channel_id = message.channel.id
    session = meeting_sessions[channel_id]
    
    session.is_active = False
    summary = session.generate_summary()
    
    embed = discord.Embed(
        title="🏁 会議終了",
        description=f"**{session.name}** が終了しました",
        color=0xff0000
    )
    embed.add_field(name="所要時間", value=f"{int(session.get_elapsed_time())}分", inline=True)
    embed.add_field(name="参加者数", value=f"{len(session.participants)}名", inline=True)
    embed.add_field(name="議事録", value="以下に詳細を送信します", inline=False)
    
    await message.channel.send(embed=embed)
    await split_and_send_messages(message, summary, 1700)
    
    # セッションを削除
    del meeting_sessions[channel_id]

async def next_agenda_item(message):
    """次の議題に進む"""
    channel_id = message.channel.id
    session = meeting_sessions[channel_id]
    
    current_agenda = session.get_current_agenda()
    if current_agenda:
        session.add_note(f"議題「{current_agenda}」完了")
    
    next_agenda = session.next_agenda()
    
    if next_agenda:
        embed = discord.Embed(
            title="📋 次の議題",
            description=f"**{next_agenda}**",
            color=0x0099ff
        )
        embed.add_field(
            name="進捗", 
            value=f"{session.current_agenda_index}/{len(session.agenda)}", 
            inline=True
        )
        embed.add_field(
            name="経過時間", 
            value=f"{int(session.get_elapsed_time())}分", 
            inline=True
        )
        embed.add_field(
            name="残り時間", 
            value=f"約{int(session.get_remaining_time())}分", 
            inline=True
        )
        
        await message.channel.send(embed=embed)
        
        # AIからの議題サポート提案
        support_prompt = f"会議の議題「{next_agenda}」について、効果的な進行方法や質問例を3つ提案してください。簡潔にお願いします。"
        ai_suggestion = await generate_response_with_text(support_prompt)
        
        await message.channel.send(f"💡 **AI進行サポート:**\n{ai_suggestion}")
    else:
        embed = discord.Embed(
            title="✅ 全議題完了",
            description="すべての議題が完了しました！会議を終了しますか？",
            color=0x00ff00
        )
        embed.add_field(name="コマンド", value="`!meeting end` で会議を終了", inline=False)
        await message.channel.send(embed=embed)

async def add_meeting_note(message, note_text):
    """会議ノートを追加する"""
    channel_id = message.channel.id
    session = meeting_sessions[channel_id]
    
    session.add_note(f"{message.author.display_name}: {note_text}")
    await message.add_reaction("📝")
    await message.channel.send(f"✅ ノートを追加しました: {note_text}")

async def add_action_item(message, action_text):
    """アクションアイテムを追加する"""
    channel_id = message.channel.id
    session = meeting_sessions[channel_id]
    
    # @メンション があるかチェック
    assignee = None
    if message.mentions:
        assignee = message.mentions[0].display_name
    
    session.add_action_item(action_text, assignee)
    await message.add_reaction("✅")
    
    assignee_text = f" (担当: {assignee})" if assignee else ""
    await message.channel.send(f"📋 アクションアイテムを追加しました: {action_text}{assignee_text}")

async def show_meeting_status(message):
    """会議の現在の状況を表示する"""
    channel_id = message.channel.id
    session = meeting_sessions[channel_id]
    
    embed = discord.Embed(
        title="📊 会議進行状況",
        description=f"**{session.name}**",
        color=0x0099ff
    )
    
    embed.add_field(name="経過時間", value=f"{int(session.get_elapsed_time())}分", inline=True)
    embed.add_field(name="残り時間", value=f"約{int(session.get_remaining_time())}分", inline=True)
    embed.add_field(name="参加者数", value=f"{len(session.participants)}名", inline=True)
    
    current_agenda = session.get_current_agenda()
    embed.add_field(name="現在の議題", value=current_agenda or "完了", inline=False)
    embed.add_field(name="進捗", value=f"{session.current_agenda_index}/{len(session.agenda)}", inline=True)
    
    embed.add_field(name="ノート数", value=f"{len(session.notes)}件", inline=True)
    embed.add_field(name="アクション数", value=f"{len(session.action_items)}件", inline=True)
    
    await message.channel.send(embed=embed)

async def show_meeting_templates(message):
    """利用可能な会議テンプレートを表示する"""
    embed = discord.Embed(
        title="📋 会議テンプレート一覧",
        description="以下のテンプレートが利用できます",
        color=0x0099ff
    )
    
    for key, template in meeting_templates.items():
        agenda_text = "\n".join([f"• {item}" for item in template["agenda"]])
        embed.add_field(
            name=f"{template['name']} (`{key}`)",
            value=f"⏱️ {template['duration']}分\n{agenda_text}",
            inline=False
        )
    
    embed.add_field(
        name="使用方法",
        value="`!meeting start <テンプレート名>` で開始\n例: `!meeting start daily_standup`",
        inline=False
    )
    
    await message.channel.send(embed=embed)

async def show_meeting_help(message):
    """会議機能のヘルプを表示する"""
    embed = discord.Embed(
        title="🤖 会議ファシリテーション機能",
        description="Botが会議の進行をサポートします！",
        color=0x9932cc
    )
    
    commands_text = """
`!meeting start [テンプレート]` - 会議開始
`!meeting end` - 会議終了
`!meeting next` - 次の議題へ進む
`!meeting note <内容>` - 議事ノート追加
`!meeting action <内容>` - アクションアイテム追加
`!meeting status` - 進行状況確認
`!meeting templates` - テンプレート一覧
`!meeting help` - このヘルプ
    """
    
    embed.add_field(name="🔧 コマンド一覧", value=commands_text, inline=False)
    embed.add_field(
        name="💡 機能",
        value="• 時間管理\n• 議題進行\n• 議事録自動作成\n• AI進行サポート\n• アクションアイテム管理",
        inline=True
    )
    embed.add_field(
        name="📋 テンプレート",
        value="• デイリースタンドアップ\n• 週次レビュー\n• ブレインストーミング\n• 振り返り\n• カスタム",
        inline=True
    )
    
    await message.channel.send(embed=embed)

#---------------------------------------------AI Generation History-------------------------------------------------           

async def generate_response_with_text(message_text):
    try:
        prompt_parts = [message_text]
        response = gemini_model.generate_content(prompt_parts)
        if response._error:
            return "❌" + str(response._error)
        return response.text
    except Exception as e:
        return "❌ Exception: " + str(e)

async def generate_response_with_image_and_text(image_data, text):
    try:
        image_parts = [{"mime_type": "image/jpeg", "data": image_data}]
        prompt_parts = [image_parts[0], f"\n{text if text else 'What is this a picture of?'}"]
        response = gemini_model.generate_content(prompt_parts)
        if response._error:
            return "❌" + str(response._error)
        return response.text
    except Exception as e:
        return "❌ Exception: " + str(e)
            
#---------------------------------------------Message History-------------------------------------------------
def update_message_history(user_id, text):
    # Check if user_id already exists in the dictionary
    if user_id in message_history:
        # Append the new message to the user's message list
        message_history[user_id].append(text)
        # If there are more than 12 messages, remove the oldest one
        if len(message_history[user_id]) > MAX_HISTORY:
            message_history[user_id].pop(0)
    else:
        # If the user_id does not exist, create a new entry with the message
        message_history[user_id] = [text]
        
def get_formatted_message_history(user_id):
    """
    Function to return the message history for a given user_id with two line breaks between each message.
    """
    if user_id in message_history:
        # Join the messages with two line breaks
        return '\n\n'.join(message_history[user_id])
    else:
        return "No messages found for this user."
    
#---------------------------------------------Sending Messages-------------------------------------------------
async def split_and_send_messages(message_system, text, max_length):
    # Split the string into parts
    messages = []
    for i in range(0, len(text), max_length):
        sub_message = text[i:i+max_length]
        messages.append(sub_message)

    # Send each part as a separate message
    for string in messages:
        await message_system.channel.send(string)    

#cleans the discord message of any <@!123456789> tags
def clean_discord_message(input_string):
    # Create a regular expression pattern to match text between < and >
    bracket_pattern = re.compile(r'<[^>]+>')
    # Replace text between brackets with an empty string
    cleaned_content = bracket_pattern.sub('', input_string)
    return cleaned_content  

#---------------------------------------------Scraping Text from URL-------------------------------------------------

async def ProcessURL(message_str):
    pre_prompt = remove_url(message_str)
    if pre_prompt == "":
        pre_prompt = SUMMERIZE_PROMPT   
    if is_youtube_url(extract_url(message_str)):
        print("Processing Youtube Transcript")   
        return await generate_response_with_text(pre_prompt + " " + get_FromVideoID(get_video_id(extract_url(message_str))))     
    if extract_url(message_str):       
        print("Processing Standards Link")       
        return await generate_response_with_text(pre_prompt + " " + extract_text_from_url(extract_url(message_str)))
    else:
        return "No URL Found"
    
def extract_url(string):
    url_regex = re.compile(
        r'(?:(?:https?|ftp):\/\/)?'  # http:// or https:// or ftp://
        r'(?:\S+(?::\S*)?@)?'  # user and password
        r'(?:'
        r'(?!(?:10|127)(?:\.\d{1,3}){3})'
        r'(?!(?:169\.254|192\.168)(?:\.\d{1,3}){2})'
        r'(?!172\.(?:1[6-9]|2\d|3[0-1])(?:\.\d{1,3}){2})'
        r'(?:[1-9]\d?|1\d\d|2[01]\d|22[0-3])'
        r'(?:\.(?:1?\d{1,2}|2[0-4]\d|25[0-5])){2}'
        r'(?:\.(?:[1-9]\d?|1\d\d|2[0-4]\d|25[0-4]))'
        r'|'
        r'(?:www.)?'  # www.
        r'(?:[a-z\u00a1-\uffff0-9]-?)*[a-z\u00a1-\uffff0-9]+'
        r'(?:\.(?:[a-z\u00a1-\uffff]{2,}))+'
        r'(?:\.(?:[a-z\u00a1-\uffff]{2,})+)*'
        r')'
        r'(?::\d{2,5})?'  # port
        r'(?:[/?#]\S*)?',  # resource path
        re.IGNORECASE
    )
    match = re.search(url_regex, string)
    return match.group(0) if match else None

def remove_url(text):
  url_regex = re.compile(r"https?://\S+")
  return url_regex.sub("", text)

def extract_text_from_url(url):
    # Request the webpage content
    headers = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
                   "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                   "Accept-Language": "en-US,en;q=0.5"}
    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            return "Failed to retrieve the webpage"

        # Parse the webpage content
        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract text from  tags
        paragraphs = soup.find_all('p')
        text = ' '.join([paragraph.text for paragraph in paragraphs])

        # Clean and return the text
        return ' '.join(text.split())
    except Exception as e:
        print(f"Error scraping {url}: {str(e)}")
        return "" 
    
#---------------------------------------------Youtube API-------------------------------------------------

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled
import urllib.parse as urlparse

def get_transcript_from_url(url):
    try:
        # parse the URL
        parsed_url = urlparse.urlparse(url)
        
        # extract the video ID from the 'v' query parameter
        video_id = urlparse.parse_qs(parsed_url.query)['v'][0]
        
        # get the transcript
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        
        # concatenate the transcript
        transcript = ' '.join([i['text'] for i in transcript_list])
        
        return transcript
    except (KeyError, TranscriptsDisabled):
        return "Error retrieving transcript from YouTube URL"

def is_youtube_url(url):
    # Regular expression to match YouTube URL
    if url == None:
        return False
    youtube_regex = (
        r'(https?://)?(www\.)?'
        r'(youtube|youtu|youtube-nocookie)\.(com|be)/'
        r'(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})'
    )

    youtube_regex_match = re.match(youtube_regex, url)
    return youtube_regex_match is not None  # return True if match, False otherwise


def get_video_id(url):
    # parse the URL
    parsed_url = urlparse.urlparse(url)
    
    if "youtube.com" in parsed_url.netloc:
        # extract the video ID from the 'v' query parameter
        video_id = urlparse.parse_qs(parsed_url.query).get('v')
        
        if video_id:
            return video_id[0]
        
    elif "youtu.be" in parsed_url.netloc:
        # extract the video ID from the path
        return parsed_url.path[1:] if parsed_url.path else None
    
    return "Unable to extract YouTube video and get text"

def get_FromVideoID(video_id):
    try:
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        
        # concatenate the transcript
        transcript = ' '.join([i['text'] for i in transcript_list])
        
        return transcript
    except (KeyError, TranscriptsDisabled):
        return "Error retrieving transcript from YouTube URL"
    

#---------------------------------------------PDF and Text Processing Attachments-------------------------------------------------

async def ProcessAttachments(message,prompt):
    if prompt == "":
        prompt = SUMMERIZE_PROMPT  
    for attachment in message.attachments:
        await message.add_reaction('📄')
        async with aiohttp.ClientSession() as session:
            async with session.get(attachment.url) as resp:
                if resp.status != 200:
                    await message.channel.send('Unable to download the attachment.')
                    return
                if attachment.filename.lower().endswith('.pdf'):
                    print("Processing PDF")
                    try:
                        pdf_data = await resp.read()
                        response_text = await process_pdf(pdf_data,prompt)
                    except Exception as e:
                        await message.channel.send('❌ CANNOT PROCESS ATTACHMENT')
                        return
                else:
                    try:
                        text_data = await resp.text()
                        response_text = await generate_response_with_text(prompt+ ": " + text_data)
                    except Exception as e:
                        await message.channel.send('CANNOT PROCESS ATTACHMENT')
                        return

                await split_and_send_messages(message, response_text, 1700)
                return
            

async def process_pdf(pdf_data,prompt):
    pdf_document = fitz.open(stream=pdf_data, filetype="pdf")
    text = ""
    for page in pdf_document:
        text += page.get_text()
    pdf_document.close()
    print(text)
    return await generate_response_with_text(prompt+ ": " + text)

#---------------------------------------------Run Bot-------------------------------------------------
bot.run(DISCORD_BOT_TOKEN)
