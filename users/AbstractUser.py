from typing import List, TYPE_CHECKING, TypeVar, Optional
from users.userType import UserType
from users.teacher.lessonType import LessonType
from botManager import BotManager
from users.tgEmail import ErrorWhenUserReserve

if TYPE_CHECKING:
    from users.teacher.lesson import Lesson, WeekLesson
    from menu.menuHandler import List
    from users.teacher.teacher import AbstractLesson
    from telegram import InlineKeyboardMarkup
    from users.tgEmail import TgEmail

UserT = TypeVar("UserT", bound='AbstractUser')

class AbstractUser:
    def __init__(self, name:str="Пользователь",
                 info:str="Информация о пользователе отсутсвует",
                   id: int = 0, phone: Optional[str] = None):
        from users.userManager import UserManager
        if id == 0:
            self._user_id = BotManager.ABSTRACT_USER_ID
            BotManager.ABSTRACT_USER_ID -= 1
            UserManager.addAbstractUser(self)
        else:
            self._user_id = id
        
        self._phone : Optional[str] = phone
        self._name : str = name
        self._info: str = info

        self._type : 'UserType' = UserType.ABSTRACT_USER

        self._reservedLessons : List['Lesson'] = []
        self._reservedWeekLessons: List['WeekLesson'] = []

    def canReserveLesson(self, lesson: 'AbstractLesson') -> bool:
        return self.reservedLessonsAmount < 4
    
    async def tryReserveLesson(self, lesson: 'AbstractLesson') -> bool:
        if not self.canReserveLesson(lesson):
            await self.sendTgEmail(ErrorWhenUserReserve())
            return False
        return await lesson.reserveIt(self, False)
    
    async def sendTgEmail(self, email: 'TgEmail'):
        pass

    async def sendMessage(self, text: str,
                           replyMarkup: Optional['InlineKeyboardMarkup'] = None,
                            isInfo=False) -> None:
        pass
    
    @property
    def reservedLessonsAmount(self) -> int:
        cnt = len(self._reservedWeekLessons)
        for lesson in self._reservedLessons:
            if lesson.type == LessonType.DAY:
                cnt += 1
        return cnt
    
    @property
    def fullInfo(self) -> str:
        return f"{self._name}\n{self._info}"
    
    @property
    def profileInfo(self) -> str:
        return self.fullInfo
    
    @property
    def reservedLessons(self) -> List['AbstractLesson']:
        out: List["AbstractLesson"] = []
        for wlesson in self._reservedWeekLessons:
            if not wlesson.isNextLessonForUser(self):
                out.append(wlesson)
        for lesson in self._reservedLessons:
            out.append(lesson)
        return out
    
    @property
    def type(self) -> UserType:
        return self._type
    
    async def teacherCanceledLesson(self, lesson: 'Lesson'):
        pass

    async def teacherCanceledWeekLesson(self, wLesson: 'WeekLesson'):
        pass