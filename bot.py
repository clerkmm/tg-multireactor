import os
import re
import logging
import asyncio
from aiohttp import web
from telegram import Update, ReactionTypeEmoji
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

TOKEN = "9267414366:AAGdUHmNW0KFPxn5x4vpPztYPupJ6ma4ELE"
DEFAULT_REACTIONS = os.environ.get("REACTIONS", "👍,🔥,❤️,🎉,🚀").split(",")

# Flexible Regex for links: supports public channels/groups (t.me/username/123) and private groups (t.me/c/3414418436/418635)
LINK_REGEX = re.compile(r"https?://t\.me/(?:c/(\d+)|([a-zA-Z0-9_]{5,}))/(\d+)")

async def health_check(request):
    return web.Response(text="Bot is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Web server started on port {port}")

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_text = (
        f"Hello {user.first_name}!\n\n"
        f"🤖 **Telegram Multi-Reactor Bot**\n\n"
        f"Send me any Telegram message link (public or private `t.me/c/...`), "
        f"and I will react to it!\n\n"
        f"📌 *Note:* I need to be a member of that group/channel (admin rights are NOT required).\n"
        f"Default reactions: `{' '.join(DEFAULT_REACTIONS)}`\n\n"
        f"Commands:\n"
        f"• `/react <link> [emoji1,emoji2,...]` - React with custom emojis\n"
        f"• `/help` - Show help guide"
    )
    await update.message.reply_text(welcome_text, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📖 **How to Use:**\n\n"
        "1. Add me to your group or channel as a regular member (no admin needed).\n"
        "2. Copy any message link from that group (including private group links like `t.me/c/...`).\n"
        "3. Send the link here in our chat (DM).\n"
        "4. I will verify my membership and instantly apply reactions!\n\n"
        "Example:\n"
        "`https://t.me/c/3414418436/418635`\n"
        "`/react https://t.me/c/3414418436/418635 🔥,❤️,🚀`"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def verify_and_react(bot, chat_id, message_id, emojis, update_msg):
    try:
        # Check if bot is member of the chat
        bot_user = await bot.get_me()
        member = await bot.get_chat_member(chat_id=chat_id, user_id=bot_user.id)
        
        if member.status in ["left", "kicked"]:
            await update_msg.reply_text(
                f"❌ I am not a member of that chat (`{chat_id}`)!\n\n"
                "Please add me to the group first, then send the link again."
            )
            return False

        # Apply reactions (filtering out invalid formatting or spacing)
        reaction_objects = [ReactionTypeEmoji(emoji=emoji.strip().strip('[]')) for emoji in emojis if emoji.strip() and emoji.strip() != '[]']
        if not reaction_objects:
            reaction_objects = [ReactionTypeEmoji(emoji="🔥")]

        await bot.set_message_reaction(
            chat_id=chat_id,
            message_id=message_id,
            reaction=reaction_objects,
            is_big=False
        )
        return True
    except Exception as e:
        err_str = str(e)
        logger.error(f"Error in verify_and_react for chat {chat_id}, msg {message_id}: {err_str}")
        if "chat not found" in err_str.lower() or "not a member" in err_str.lower():
            await update_msg.reply_text(
                f"❌ I cannot access chat `{chat_id}`. Please make sure I am added as a member to that private group."
            )
        else:
            await update_msg.reply_text(f"❌ Failed to react: {err_str}")
        return False

async def react_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "⚠️ Usage: `/react <telegram_message_link> [emoji1,emoji2,emoji3]`\n"
            "Example: `/react https://t.me/c/3414418436/418635 🔥,❤️,👍`",
            parse_mode="Markdown"
        )
        return

    link = args[0]
    emojis = DEFAULT_REACTIONS
    if len(args) > 1:
        # Join remaining args in case emojis have spaces or commas
        joined_args = " ".join(args[1:])
        emojis = [e.strip() for e in joined_args.replace("[", "").replace("]", "").split(",") if e.strip()]

    match = LINK_REGEX.search(link)
    if not match:
        await update.message.reply_text("❌ Invalid Telegram message link format.")
        return

    private_chat_id, username, message_id_str = match.groups()
    message_id = int(message_id_str)
    chat_id = int(f"-100{private_chat_id}") if private_chat_id else f"@{username}"

    success = await verify_and_react(context.bot, chat_id, message_id, emojis, update.message)
    if success:
        await update.message.reply_text(f"✅ Successfully added reactions to the message!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or update.message.caption
    if not text:
        return

    matches = LINK_REGEX.findall(text)
    if not matches:
        return

    for match in matches:
        private_chat_id, username, message_id_str = match
        message_id = int(message_id_str)
        chat_id = int(f"-100{private_chat_id}") if private_chat_id else f"@{username}"

        success = await verify_and_react(context.bot, chat_id, message_id, DEFAULT_REACTIONS, update.message)
        if success:
            try:
                await update.message.react(reaction=ReactionTypeEmoji(emoji="⚡"))
            except Exception:
                pass
            logger.info(f"Successfully reacted to private/public chat {chat_id} message {message_id}")

async def main():
    if not TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable is missing!")

    await start_web_server()

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("react", react_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Starting Telegram Multi-Reaction Bot...")
    await application.initialize()
    await application.start()
    await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
    
    try:
        await asyncio.Event().wait()
    finally:
        await application.stop()
        await application.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
