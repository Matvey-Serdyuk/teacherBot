from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, time
from typing import (Tuple, TYPE_CHECKING, List, override, cast, Optional, TypeVar,
                    Generic)
from users.tgEmail import LessonSoonTgEmail, TgEmail
from abc import ABC, abstractmethod
from users.teacher.lessonType import LessonType
from botManager import BotManager
from users.AbstractUser import UserT
if TYPE_CHECKING:
    from users.teacher.teacher import Teacher

AbstractLessonT = TypeVar('AbstractLessonT', bound='AbstractLesson')

WEEKDAYS_RU = {
    0: "Пн",
    1: "Вт",
    2: "Ср",
    3: "Чт",
    4: "Пт",
    5: "Сб",
    6: "Вс"
}
WEEKDAYS_RU_FULL = {
    0: "Понедельник",
    1: "Вторник",
    2: "Среда",
    3: "Четверг",
    4: "Пятница",
    5: "Суббота",
    6: "Воскресенье"
}


class AbstractLesson(Generic[UserT], ABC):    
    def isCrossLesson(self, lesson: 'Lesson', checkCollision: bool = False) -> bool:
        return False
    
    def isCrossWeekLesson(self, weekLesson: 'WeekLesson', checkCollision: bool = False) -> bool:
        return False
    
    def isCross(self, lesson: 'AbstractLesson', checkCollision: bool = False) -> bool:
        if lesson.type == LessonType.WEEK:
            return self.isCrossWeekLesson(cast('WeekLesson', lesson), checkCollision)
        elif lesson.type.isOnDay:
            return self.isCrossLesson(cast('Lesson', lesson), checkCollision)
        return False
    
    def __init__(self, teacher: Optional['Teacher']=None, user: Optional['UserT'] = None,
                 id : Optional[int]=None):
        self._teacher: Optional['Teacher'] = teacher
        self._user: Optional['UserT'] = user
        self._type: 'LessonType' = LessonType.UNKOWN
        self._isCanceled = False
        if id is None:
            self._id = BotManager.LESSON_ID
            BotManager.LESSON_ID += 1
        else:
            self._id = id
    
    async def addForTeacher(self, teacher: 'Teacher'):
        self._teacher = teacher

    async def reserveIt(self, user: 'UserT', sayAboutIt: bool = True) -> bool:
        return False

    def canBeReserved(self):
        return not self.isReserved and not self._isCanceled

    @property
    def displayDate(self) -> str:
        return "нет displayDate"

    @abstractmethod
    def remove(self) -> bool:
        pass

    @abstractmethod
    def checkToCreateForTeacher(self, teacher: 'Teacher') -> tuple[bool, str]:
        pass

    def hasHim(self, user: 'UserT'):
        return self._user is user or self._teacher is user

    @property
    def isReserved(self) -> bool:
        return self._user is not None and self._teacher is not None
    
    @property
    def type(self) -> 'LessonType':
        return self._type
    
    def getFullInfo(self, user: 'UserT') -> str:
        return f"{self.fullInfo}"
    
    @property
    def fullInfo(self):
        return "нет full info"
    
    @property
    def sortKey(self):
        return lambda x: x._isCanceled
    

class Lesson(AbstractLesson['UserT']):
    def __init__(self, date: datetime, type: 'LessonType' = LessonType.DAY,
                  teacher: Optional['Teacher'] = None, user: Optional['UserT'] = None,
                  id : Optional[int] = None):
        super().__init__(teacher, user, id)
        if date.tzinfo is None:
            date = date.now(ZoneInfo("Europe/Moscow"))
        self._date = date
        self.wasSended = False
        self._type = type

    @override
    @property
    def displayDate(self) -> str:
        weekday_num = self._date.weekday()
        weekday_abbr = WEEKDAYS_RU[weekday_num]

        date_part = self._date.strftime("%d.%m")
        time_part = self._date.strftime("%H:%M")
        
        return f"{date_part} ({weekday_abbr}) {time_part}"
    
    def isThisDay(self, year: int, month: int, day: int) -> bool:
        return (year == self._date.year and month == self._date.month
                and day == self._date.day)
    
    @override
    async def reserveIt(self, user: 'UserT', sayAboutIt: bool =True) -> bool:
        if self._teacher is None or self._isCanceled:
            return False
        self._user = user
        assert self._teacher is not None
        await self._teacher.userReservedLesson(user, self, sayAboutIt)
        user._reservedLessons.append(self)
        return True
    
    @override
    def isCrossLesson(self, lesson: 'Lesson', checkCollision: bool = False) -> bool:
        if self._teacher is None:
            return False
        if checkCollision:
            return self._date == lesson._date
        return (abs(self._date - lesson._date) <
                timedelta(minutes=self._teacher._distanceBetweenLessons))
    
    @override
    def isCrossWeekLesson(self, weekLesson: 'WeekLesson', checkCollision: bool = False):
        if self._teacher is None:
            return False
        if weekLesson._weekday != self.weekday:
            return False
        if checkCollision:
            return weekLesson.timeToMinutes == self.timeToMinutes
        return (abs(weekLesson.timeToMinutes - self.timeToMinutes) < 
        self._teacher._distanceBetweenLessons * 60)
    
    def isPassed(self, teacher: Optional['Teacher'] = None) -> bool:
        if teacher is None and self._teacher is not None:
            teacher = self._teacher
        if teacher is None:
            return False
        now_msk = datetime.now(ZoneInfo("Europe/Moscow"))
        if self.isReserved:
            return self._date <= now_msk
        return (self._date - now_msk <=
            timedelta(hours=teacher._minTimeToLessonForReserve))
    
    async def sendIfSoon(self):
        now_msk = datetime.now(ZoneInfo("Europe/Moscow"))
        if (self.isReserved and (self._date - now_msk) <= timedelta(minutes=60)
        and not self.wasSended):
            await self._user.sendTgEmail(LessonSoonTgEmail(self._user, self))
            await self._teacher.sendTgEmail(LessonSoonTgEmail(self._teacher, self))
            self.wasSended = True

    @override
    @property
    def fullInfo(self) -> str:
        return "Время: " + self.displayDate
    
    @override
    async def addForTeacher(self, teacher: 'Teacher') -> None:
        await super().addForTeacher(teacher)
        teacher._lessons.append(self)

    @override
    def remove(self) -> bool:
        if self._teacher is None:
            return False
        self._isCanceled = True
        if self in self._teacher._lessons:
            self._teacher._lessons.remove(self)
            self._teacher = None
            return True
        if self in self._teacher._reservedLessons:
            self._teacher._reservedLessons.remove(self)
            self._teacher = None
            assert self._user is not None
            if self in self._user._reservedLessons:
                self._user._reservedLessons.remove(self)
                self._user = None
            return True
        return False
    
    @override
    def checkToCreateForTeacher(self, teacher : Optional['Teacher']=None) -> Tuple[bool, str]:
        if teacher is None:
            if self._teacher is None:
                return (False, "не найден учитель")
            teacher = self._teacher
        if self.isPassed(teacher):
            return (False, "ограничение на мин. время до начала занятия")
        for lesson in teacher._lessons:
            if lesson.isCross(self, True):
                return (False, "занятие на это время уже существует")
        for resLesson in teacher._reservedLessons:
            if resLesson.isCrossLesson(self):
                return (False, "пересекается с согласованным занятием")
        return (True, "")
    
    @override
    def getFullInfo(self, user: 'UserT') -> str:
        info = super().getFullInfo(user) + "\n"
        if user is self._teacher:
            if self._user is not None:
                info += self._user.fullInfo
            else:
                info += "Занятие свободно"
        elif user is self._user:
            if self._teacher is not None:
                info += self._teacher.fullInfo
            else:
                info += "Преподаватель не назначен"
        return info
    
    @property
    def weekday(self) -> int:
        return self._date.weekday()
    
    @property
    def timeToMinutes(self):
        return self._date.hour * 60 + self._date.minute
    
    @override
    @property
    def sortKey(self):
        return lambda x: x._date


class WeekLesson(AbstractLesson['UserT']):    
    def __init__(self, weekday: int, time: time,
                  teacher: 'Teacher', user: Optional['UserT'] = None,
                    id : Optional[int] = None):
        super().__init__(teacher, user, id)
        self._weekday = weekday
        self._time = time
        self._lastGeneratedLesson: Optional['Lesson'] = None
        self._type = LessonType.WEEK

    def generateForDate(self, date: datetime) -> Lesson:
        lesDate = datetime(
            year=date.year,
            month=date.month,
            day=date.day,
            hour=self._time.hour,
            minute=self._time.minute,
            tzinfo=ZoneInfo("Europe/Moscow")
        )

        return Lesson(lesDate, type=LessonType.WEEK_GENERATED,
                       teacher=self._teacher, user=self._user)

    def getNearLesson(self, ind: int=0) -> Lesson:
        assert self._teacher is not None
        now = datetime.now(ZoneInfo("Europe/Moscow"))
        today_weekday = now.weekday()

        days_ahead = (self._weekday - today_weekday) % 7
        next_date = now + timedelta(days=days_ahead)
        
        candidate = self.generateForDate(next_date)
        needAdd = 0
        if (candidate._date - now <= 
            timedelta(hours=self._teacher._minTimeToLessonForReserve)):
            needAdd = 1
        next_date += timedelta(weeks=needAdd+ind)

        return self.generateForDate(next_date)
    
    def getNearLessons(self, amount: int) -> List[Lesson]:
        ans = []
        for i in range(amount):
            ans.append(self.getNearLesson(i))
        return ans
    
    def getNextNotReservedLesson(self) -> Lesson:
        if (self._lastGeneratedLesson is not None and
             not self._lastGeneratedLesson.isPassed() and
               self._lastGeneratedLesson.canBeReserved()):
            return self._lastGeneratedLesson
        assert self._teacher is not None
        i = -1
        isCrossed = True
        while isCrossed:
            i += 1
            lesson: 'Lesson' = self.getNearLesson(i)
            if self._teacher.checkLessonToCreate(lesson)[0]:
                isCrossed = False
            if (self._lastGeneratedLesson is not None and
                 lesson._date == self._lastGeneratedLesson._date and
                    self._lastGeneratedLesson._isCanceled):
                isCrossed = True
        return self.getNearLesson(i)
    
    async def generateLessonForTeacherIfNeed(self) -> Optional['Lesson']:
        if (self._lastGeneratedLesson is None or 
        self._lastGeneratedLesson.isPassed()):
            if self._teacher is None:
                return None
            lesson: 'Lesson' = self.getNextNotReservedLesson()
            self._teacher._lessons.append(lesson)
            if self.isReserved:
                assert self._user is not None
                await self.reserveIt(self._user, False)
            self._lastGeneratedLesson = lesson
            return self._lastGeneratedLesson
        return self._lastGeneratedLesson
    
    def isNextLessonForUser(self, user: 'UserT') -> bool:
        return (self._lastGeneratedLesson is not None and
                 not self._lastGeneratedLesson._isCanceled and
                   self._lastGeneratedLesson._user == user)
    
    @property
    def isReservedOnlyNextLesson(self) -> bool:
        return (not self.isReserved and self._lastGeneratedLesson is not None
                and self._lastGeneratedLesson.isReserved)

    @override
    async def reserveIt(self, user: 'UserT', sayAboutIt: bool = True):
        if self._teacher is None or self._isCanceled:
            return
        lesson: Optional['Lesson'] = (await self._teacher.
                                      userReservedWeekLesson(user, self,sayAboutIt))
        if lesson is None:
            return
        user._reservedWeekLessons.append(self)
        self._user = user

        await user.sendTgEmail(TgEmail(
            "Первое занятие по фиксированому расписанию: \n"
            + lesson.fullInfo + "\n "))
        
        if (self._lastGeneratedLesson is not None and 
                lesson._date == self._lastGeneratedLesson._date and
                self._lastGeneratedLesson.canBeReserved()):
            await self._lastGeneratedLesson.reserveIt(user, False)

    @override
    def isCrossWeekLesson(self, lesson: 'WeekLesson', checkCollision: bool = False) -> bool:
        assert self._teacher is not None
        if lesson._weekday != self._weekday:
            return False
        if checkCollision:
            return self.timeToMinutes == lesson.timeToMinutes
        return (abs(self.timeToMinutes - lesson.timeToMinutes) <
                 self._teacher._distanceBetweenLessons)
    
    @override
    def isCrossLesson(self, lesson: 'Lesson', checkCollision = False):
        return lesson.isCrossWeekLesson(self, checkCollision)

    @override
    async def addForTeacher(self, teacher):
        await super().addForTeacher(teacher)
        teacher._weekLessons.append(self)
        await self.generateLessonForTeacherIfNeed()

    @override
    def remove(self) -> bool:
        if self._teacher is None:
            return False
        self._isCanceled = True
        if self in self._teacher._weekLessons:
            self._teacher._weekLessons.remove(self)
            self._teacher = None
            return True
        if self in self._teacher._reservedWeekLessons:
            self._teacher._weekLessons.remove(self)
            self._teacher = None
            assert self._user is not None
            if self in self._user._reservedWeekLessons:
                self._user._reservedWeekLessons.remove(self)
                self._user = None
            return True
        return False
    
    @override
    def checkToCreateForTeacher(self, teacher: 'Teacher') -> Tuple[bool, str]:
        for lesson in teacher._weekLessons:
           if lesson.isCrossWeekLesson(self, True):
               return (False, "На такое время уже задано недельное занятие")
        for lesson in teacher._reservedWeekLessons:
            if lesson.isCrossWeekLesson(self):
                return (False, "Пересекается с регулярным занятием")
        return (True, '')

    @property
    def timeToMinutes(self):
        return self._time.hour * 60 + self._time.minute
    
    @override
    @property
    def displayDate(self) -> str:
        weekday_full = WEEKDAYS_RU_FULL[self._weekday]

        time_part = self._time.strftime("%H:%M")
        
        return f"{time_part} {weekday_full}"
    
    @override
    @property
    def fullInfo(self) -> str:
        return "Время: " + self.displayDate
    
    @override
    def getFullInfo(self, user: 'UserT'):
        info = "\n==========================\nЗанятие в ближайшую неделю \n"
        if (self._lastGeneratedLesson is not None and
             not self._lastGeneratedLesson._isCanceled and
             self._lastGeneratedLesson.hasHim(user)):
            if self.isReserved:
                if user is self._teacher:
                    info += self._lastGeneratedLesson.getFullInfo(user)
                else:
                    info += "нет доступа"
            else:
                info += self._lastGeneratedLesson.fullInfo
        else:
            info += "нет"
        info += "\n==========================\n\n"

        if self.isReserved:
            assert self._teacher is not None and self._user is not None
            if user is self._teacher:
                info += self._user.fullInfo
            elif user is self._user:
                info += self._teacher.fullInfo
        else:
            info += "на регулярку никто не записан"
        
        info += "\n" + super().getFullInfo(user)
        return info
    
    @override
    @property
    def sortKey(self):
        return lambda x: x.timeToMinutes


    
def createWeekLessons(weekdays: List[int], time_str: str,
                      teacher: Optional['Teacher'] = None) -> Tuple[List['WeekLesson'], List[str]]:
    lessons: List['WeekLesson'] = []
    errorsMsg: List[str] = []

    times = time_str.split()

    for t_str in times:
        try:
            t = datetime.strptime(t_str, "%H:%M").time()
            for weekday in weekdays:
                if not (0 <= weekday <= 6):
                    errorsMsg.append(f"Некорректный день недели: {weekday}")
                    continue
                wlesson : 'WeekLesson' = WeekLesson(weekday, t, cast('Teacher', teacher))
                if teacher is not None:
                    reply: Tuple[bool, str] = teacher.checkLessonToCreate(wlesson)
                    if not reply[0]:
                        errorsMsg.append(reply[1])
                        continue
                
                lessons.append(wlesson)

        except ValueError:
            errorsMsg.append(f"Неверный формат времени '{t_str}', ожидается 'чч:мм'")
            continue

    return lessons, errorsMsg

        

def createLessons(dates: List[datetime], time_str: str,
                   teacher: Optional['Teacher']=None) -> Tuple[List['Lesson'], List[str]]:
    msk_tz = ZoneInfo("Europe/Moscow")
    now_msk = datetime.now(msk_tz)
    lessons: List['Lesson'] = []
    errorsMsg: List[str] = []
    times = time_str.split()

    for t_str in times:
        try:
            t = datetime.strptime(t_str, "%H:%M").time()
            for date in dates:
                lesson_datetime = datetime(
                    date.year, date.month, date.day,
                    t.hour, t.minute, tzinfo=msk_tz
                )

                if lesson_datetime < now_msk:
                    errorsMsg.append(f"Дата {lesson_datetime.strftime('%d.%m %H:%M')} уже прошла.")
                    continue

                lesson: 'Lesson' = Lesson(lesson_datetime)
                if teacher is not None:
                    test = teacher.checkLessonToCreate(lesson)
                    if not test[0]:
                        errorsMsg.append(
                            f"{lesson_datetime.strftime('%d.%m %H:%M')} "+
                            f"({test[1]})")
                        continue
                lessons.append(lesson)

        except ValueError:
            errorsMsg.append(f"Неверный формат времени: '{t_str}', ожидается 'чч:мм'")
            continue

    return lessons, errorsMsg
