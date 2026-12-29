import os
import asyncio
import feedparser
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# ========== Configuration ==========
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

# Sports news RSS sources (can be added or removed freely)
RSS_SOURCES = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
    ("ESPN", "https://www.espn.com/espn/rss/news"),
    ("Sky Sports", "https://www.skysports.com/rss/12040"),
]

# Auto-push interval (seconds). Set to 0 to disable auto-push.
PUSH_INTERVAL = int(os.environ.get("PUSH_INTERVAL", "1800"))  # Default 30 minutes

# ========== Tools ==========
def fetch_headlines(limit_per_source=3):
    """Fetch latest sports news headlines from RSS sources"""
    all_items = []
    for name, url in RSS_SOURCES:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:limit_per_source]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "")
                if title:
                    all_items.append(f"• [{name}] {title}\n{link}")
        except Exception as e:
            print(f"[WARN] Failed to fetch {name}: {e}")
    return all_items


def format_news(items, max_items=8):
    """Format news list as short text"""
    if not items:
        return "No sports news available right now. Please try again later."
    lines = items[:max_items]
    text = "⚽ Latest Sports Headlines\n\n" + "\n\n".join(lines)
    if len(text) > 4000:
        text = text[:3990] + "\n\n..."
    return text


# ========== Command Handlers ==========
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message (triggered when user sends /start)"""
    welcome = (
        "⚽ Welcome to Sports News Bot!\n\n"
        "I can send you the latest sports headlines.\n"
        "Use /news to get updates anytime."
    )
    await update.message.reply_text(welcome)


async def news_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Manually fetch news"""
    await update.message.reply_text("Fetching latest sports news...")
    items = await asyncio.to_thread(fetch_headlines)
    text = format_news(items)
    await update.message.reply_text(text, disable_web_page_preview=True)


# ========== Auto Push (Optional) ==========
async def push_news(context: ContextTypes.DEFAULT_TYPE):
    """Periodic push task: send to all subscribed chats"""
    # Note: This example pushes to a fixed CHAT_ID.
    # For multi-user push, you would need to store chat_ids in a database/file.
    chat_id = os.environ.get("PUSH_CHAT_ID")
    if not chat_id:
        return
    items = await asyncio.to_thread(fetch_headlines)
    if items:
        text = format_news(items, max_items=5)
        try:
            await context.bot.send_message(
                chat_id=int(chat_id),
                text=text,
                disable_web_page_preview=True,
            )
        except Exception as e:
            print(f"[WARN] Push failed: {e}")


# ========== Main Program ==========
def main():
    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable is not set")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("news", news_command))

    # Optional: auto-push
    if PUSH_INTERVAL > 0 and os.environ.get("PUSH_CHAT_ID"):
        job_queue = app.job_queue
        if job_queue:
            job_queue.run_repeating(push_news, interval=PUSH_INTERVAL, first=60)
            print(f"[INFO] Auto-push enabled, interval={PUSH_INTERVAL}s")
        else:
            print("[WARN] JobQueue unavailable, auto-push disabled")

    print("[INFO] Bot starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
