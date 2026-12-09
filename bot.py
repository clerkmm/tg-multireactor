import os
import re
import logging
import asyncio
from telegram import Update, ReactionTypeEmoji
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Get environment variables
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
DEFAULT_REACTIONS = os.environ.get("REACTIONS", "👍,🔥,❤️,🎉,🚀").split(",")

# Regex to parse Telegram message links
# Matches: https://t.me/channelname/123 or https://t.me/c/1234567890/123
LINK_REGEX = re.compile(r"https?://t\.me/(?:c/(\d+)|([a-zA-Z0-9_]{5,}))/(\d+)")

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send a welcome message when the command /start is issued."""
    user = update.effective_user
    welcome_text = (
        f"Hello {user.first_name}!\n\n"
        f"Send me any Telegram message link (e.g. `https://t.me/username/123`), "
        f"and I will instantly react with multiple emojis simultaneously: `{' '.join(DEFAULT_REACTIONS)}`\n\n"
        f"You can also use `/react <link> [emoji1,emoji2,...]`"
    )
    await update.message.reply_text(welcome_text, parse_mode="Markdown")

async def react_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /react command with optional custom emojis."""
    args = context.args
    if not args:
        await update.message.reply_text("Usage: `/react <telegram_message_link> [emoji1,emoji2]`", parse_mode="Markdown")
        return

    link = args[0]
    custom_reactions = DEFAULT_REACTIONS
    if len(args) > 1:
        custom_reactions = args[1].split(",")

    await process_reaction_link(update, link, [e.strip() for e in custom_reactions if e.strip()])

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Detects message links in text messages and triggers reactions automatically."""
    text = update.message.text or update.message.caption
    if not text:
        return

    matches = LINK_REGEX.findall(text)
    if not matches:
        return

    for match in matches:
        private_chat_id, username, message_id_str = match
        message_id = int(message_id_str)

        if private_chat_id:
            # Private supergroup/channel ID format in t.me/c/ID/MSG_ID
            # Telegram internal chat ID for channels/supergroups starts with -100
            chat_id = int(f"-100{private_chat_id}")
        else:
            chat_id = f"@{username}"

        try:
            reactions = [ReactionTypeEmoji(emoji=emoji.strip()) for emoji in DEFAULT_REACTIONS]
            await context.bot.set_message_reaction(
                chat_id=chat_id,
                message_id=message_id,
                reaction=reactions,
                is_big=False
            )
            logger.info(f"Successfully reacted to chat {chat_id} message {message_id} with {DEFAULT_REACTIONS}")
            await update.message.react(reaction=ReactionTypeEmoji(emoji="⚡"))
        except Exception as e:
            logger.error(f"Failed to react to link: {e}")
            await update.message.reply_text(f"❌ Failed to react: {e}")

async def process_reaction_link(update: Update, link: str, emojis: list):
    match = LINK_REGEX.search(link)
    if not match:
        await update.message.reply_text("❌ Invalid Telegram message link format.")
        return

    private_chat_id, username, message_id_str = match.groups()
    message_id = int(message_id_str)

    if private_chat_id:
        chat_id = int(f"-100{private_chat_id}")
    else:
        chat_id = f"@{username}"

    try:
        reactions = [ReactionTypeEmoji(emoji=emoji) for emoji in emojis]
        await update.get_bot().set_message_reaction(
            chat_id=chat_id,
            message_id=message_id,
            reaction=reactions,
            is_big=False
        )
        await update.message.reply_text(f"✅ Successfully added {len(emojis)} reactions!")
    except Exception as e:
        logger.error(f"Error setting reactions: {e}")
        await update.message.reply_text(f"❌ Error: {e}")

def main():
    if not TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable is missing!")

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("react", react_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Starting Telegram Multi-Reaction Bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
