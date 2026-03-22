from menu.menuHandler import Menu
from menu.menuHandler import buttonPress
from events.abstractEvents import EventType, TextMessageEvent
from users.userType import UserType
from botManager import BotManager
from users.tgEmail import CancelLessonTgEmail, CancelWeekLessonTgEmail
from typing import TYPE_CHECKING, List, Optional, cast, override
from users.AbstractUser import AbstractUser
if TYPE_CHECKING:
    from menu.menuHandler import ExtraMenu
    from events.abstractEvents import Event
    from users.teacher.teacher import Lesson, WeekLesson
    from telegram import InlineKeyboardMarkup
    from users.tgEmail import TgEmail

class User(AbstractUser):
    def __init__(self, user_id: int, name:str="Пользователь", phone:Optional[str]=None,
                 info:str="Информация о пользователе отсутсвует"):
        super().__init__(name, info, user_id, phone)
        self._type : 'UserType' = UserType.USER

        self._prevMenu : Optional[Menu] = None
        self._menu : Optional[Menu] = None
        self._event : Optional[Event] = None
        self.lastMsgId: Optional[int] = None
        self._tgEmails: List['TgEmail'] = []
        self._extraMenus: List['ExtraMenu'] = []

    @override
    async def sendMessage(self, text: str,
                           replyMarkup: Optional['InlineKeyboardMarkup'] = None,
                            isInfo=False) -> None:
        msg = await BotManager.getBot().send_message(
            chat_id=self._user_id,
            text=text,
            reply_markup=replyMarkup)
        
        if not isInfo:
            if self.lastMsgId is not None:
                try:
                    (await BotManager.getBot().
                    delete_message(chat_id=self._user_id, message_id=self.lastMsgId))
                except Exception:
                    pass

            self.lastMsgId = msg.message_id
    

    async def openMenu(self, menu: Menu, isNextMenu: bool = True) -> None:
        if menu is None:
            return
        menu.update()
        await self.sendMessage(menu._title, menu.render_keyboard())
        if isNextMenu:
            if (self._event is not None and self._event.type == EventType.TEXT_MESSAGE):
                self.endEvent()
            menu.prevMenu = self._menu
            menu.wasOpen(self)
        self._menu = menu

    async def pressButton(self, callbackData: str) -> None:
        if self._menu is not None:
            await buttonPress(self, self._menu.buttons, callbackData)
            
        for extraMenu in self._extraMenus:
            await buttonPress(self, extraMenu.buttons, callbackData)
    
    async def sendHelp(self):
        self.endEvent()
        await self.sendMessage("Вот доступные команды:\n"
                                    "/start - Открыть основное меню\n"
                                    "/help - получить сообщение с доступными командами\n")

    async def handleText(self, text: str) -> None:
        if self._event is None:
            return
        if self._event.type == EventType.TEXT_MESSAGE:
            event: TextMessageEvent = cast('TextMessageEvent', self._event)
            await event.event(self, text)

    def endEvent(self, event: Optional['Event'] = None):
        if event is None or self._event is event:
            self._event = None
    
    async def cancelLesson(self, lesson: Optional['Lesson'],
                           sayAboutIt : bool = True) -> None:
        if lesson in self._reservedLessons:
            self._reservedLessons.remove(lesson)
            lesson._user = None
            assert lesson._teacher is not None
            await lesson._teacher.userCanceledLesson(self, lesson, sayAboutIt)
    
    async def cancelWeekLesson(self, weekLesson: 'WeekLesson',
                                sayAboutIt : bool = True) -> None:
        if weekLesson in self._reservedWeekLessons:
            await self.cancelLesson(weekLesson._lastGeneratedLesson, sayAboutIt)
            self._reservedWeekLessons.remove(weekLesson)
            weekLesson._user = None
            assert weekLesson._teacher is not None
            await weekLesson._teacher.userCanceledWeekLesson(self, weekLesson,
                                                              sayAboutIt)
    
    @override
    async def teacherCanceledLesson(self, lesson: 'Lesson') -> None:
        assert lesson._teacher is not None
        self._reservedLessons.remove(lesson)
        await self.sendTgEmail(CancelLessonTgEmail(lesson._teacher, lesson))

    @override
    async def teacherCanceledWeekLesson(self, weekLesson: 'WeekLesson') -> None:
        assert weekLesson._teacher is not None
        self._reservedWeekLessons.remove(weekLesson)
        await self.sendTgEmail(CancelWeekLessonTgEmail(weekLesson._teacher, weekLesson))
    
    @override
    async def sendTgEmail(self, email: 'TgEmail'):
        from menu.tgEmailMenu import tgEmailMessageMenu
        self._tgEmails.append(email)
        await self.openExtraMenu(tgEmailMessageMenu(self))
    
    def removeTgEmail(self, email: 'TgEmail'):
        if email in self._tgEmails:
            self._tgEmails.remove(email)
    
    def clearTgEmails(self):
        self._tgEmails.clear()

    async def openExtraMenu(self, menu: 'ExtraMenu'):
        if menu is None:
            return
        menu.update()
        msg = await BotManager.getBot().send_message(
            chat_id=self._user_id,
            text=menu._title,
            reply_markup=menu.render_keyboard())
        await menu.setData(msg.message_id, self)
        self._extraMenus.append(menu)
    
    async def closeExtraMenu(self, menu: 'ExtraMenu'):
        if menu not in self._extraMenus:
            return
        self._extraMenus.remove(menu)
        await menu.remove()

    def getWeekLessonByLesson(self, lesson: 'Lesson') -> Optional['WeekLesson']:
        for weekLesson in self._reservedWeekLessons:
            if weekLesson._lastGeneratedLesson == lesson:
                return weekLesson
        return None
    
    @override
    @property
    def fullInfo(self) -> str:
        return f"{self._name}\n{self._info}\n{self._phone}"
    
    @property
    def lessons(self) -> List['Lesson']:
        return self._reservedLessons
    
    @property
    def emailsAmount(self) -> int:
        return len(self._tgEmails)
    
    @property
    def isRegistered(self) -> bool:
        return self._phone is not None