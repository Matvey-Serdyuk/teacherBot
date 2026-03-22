from logging import basicConfig, INFO
from telegram import Update
from telegram.ext import (Application, CommandHandler, MessageHandler, filters,
CallbackQueryHandler)
from botManager import BotManager
from users.userManager import UserManager
from handler import (userMessage, handleContact, start, help_command, button_press,
                     updateUserData)
from config import TOKEN
from data.dataManager import saveAll
from streams import checkLessons

basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=INFO
)

def main() -> None:   
    application = (Application.builder().token(TOKEN).
    post_init(UserManager.onStartup).build())
    
    BotManager.init(application.bot)
    UserManager.init()

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND &
                                           ~filters.CONTACT, userMessage))
    application.add_handler(MessageHandler(filters.CONTACT, handleContact))
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(button_press))
    application.add_handler(MessageHandler(filters.ALL, updateUserData))

    assert application.job_queue is not None
    application.job_queue.run_repeating(checkLessons, interval=60, first=0)
    application.job_queue.run_repeating(saveAll, interval=60)

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
