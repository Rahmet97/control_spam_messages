import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot token from environment variable
load_dotenv()
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is required")

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Forbidden words and symbols
FORBIDDEN_CONTENT = os.getenv('FORBIDDEN_CONTENT').split(',')

async def check_message_content(text: str) -> bool:
    """Check if message contains forbidden content"""
    if not text:
        return False
    
    text_lower = text.lower()
    for forbidden in FORBIDDEN_CONTENT:
        if forbidden.lower() in text_lower:
            return True
    return False

@dp.message()
async def filter_messages(message: Message):
    """Filter messages and remove users who send forbidden content"""
    try:
        # Skip if message is from a bot or in private chat
        if message.from_user.is_bot or message.chat.type == 'private':
            return
            
        # Check if message contains forbidden content
        if await check_message_content(message.text or message.caption or ""):
            logger.info(f"Forbidden content detected from user {message.from_user.id} (@{message.from_user.username})")
            
            # Delete the message
            try:
                await message.delete()
                logger.info(f"Deleted message from user {message.from_user.id}")
            except TelegramBadRequest as e:
                logger.error(f"Failed to delete message: {e}")
            
            # Remove user from group (only in groups/supergroups)
            if message.chat.type in ['group', 'supergroup']:
                try:
                    await bot.ban_chat_member(
                        chat_id=message.chat.id,
                        user_id=message.from_user.id
                    )
                    logger.info(f"Banned user {message.from_user.id} from chat {message.chat.id}")
                    
                    # Unban immediately to just kick (not permanently ban)
                    await bot.unban_chat_member(
                        chat_id=message.chat.id,
                        user_id=message.from_user.id,
                        only_if_banned=True
                    )
                    logger.info(f"Kicked user {message.from_user.id} (@{message.from_user.username})")
                    
                except TelegramForbiddenError:
                    logger.error("Bot doesn't have permission to ban users")
                except TelegramBadRequest as e:
                    logger.error(f"Failed to ban user: {e}")
                
    except Exception as e:
        logger.error(f"Error processing message: {e}")

@dp.message(Command("start"))
async def start_command(message: Message):
    """Handle /start command"""
    await message.reply(
        "🤖 Telegram Filter Bot активирован!\n\n"
        "Бот проверяет сообщения в группе.",
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    """Handle /help command"""
    await message.reply(
        "ℹ️ Помощь по боту:\n\n"
        "Этот бот автоматически фильтрует сообщения в группе.",
    )

async def main():
    """Main function to run the bot with polling"""
    try:
        logger.info("Starting Telegram Filter Bot with polling...")
        
        # Get bot info
        me = await bot.get_me()
        logger.info(f"Bot started: @{me.username}")
        
        # Start polling
        await dp.start_polling(bot, skip_updates=True)
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
