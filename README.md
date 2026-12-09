# Telegram Multi-Reaction Bot

A high-speed Telegram bot that automatically applies multiple simultaneous reactions to messages when provided with a Telegram message link (`t.me/...`).

## Features
- **Simultaneous Multi-Reactions**: Reacts with multiple emojis at once using Telegram Bot API.
- **Auto-Detection**: Paste any message link directly in chat to trigger reactions.
- **Customizable Emojis**: Configure default reactions via environment variables.

## Deployment on Render
1. Create a new Web Service on Render, connected to your GitHub repository.
2. Select **Python 3** environment / Singapore region.
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `python bot.py`
5. **Environment Variables**:
   - `TELEGRAM_BOT_TOKEN`: Your bot token from @BotFather
   - `REACTIONS`: Comma-separated emojis (default: `👍,🔥,❤️,🎉,🚀`)
