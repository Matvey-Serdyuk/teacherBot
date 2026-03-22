from telegram import Bot
from typing import Optional

class BotManager:
    _bot: Optional[Bot] = None
    ABSTRACT_USER_ID: int = -1
    LESSON_ID : int = 0

    @classmethod
    def init(cls, bot: Bot):
        cls._bot = bot

    @classmethod
    def getBot(cls) -> Bot:
        if cls._bot is None:
            raise RuntimeError("BotManager не инициализирован!")
        return cls._bot
