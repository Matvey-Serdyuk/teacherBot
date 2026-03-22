from users.user import User
from users.userType import UserType
from users.teacher.lesson import *
from events.textMessageEvents import CreateLessonEvent, CreateWeekLessonEvent
from menu.lessons.createLessonsMenu import (createCreateLessonsMenu,
createCreateWeekLessonsMenu)
from users.tgEmail import (UserReserveLessonTgEmail, CancelLessonTgEmail,
                           UserReserveWeekLessonTgEmail, CancelWeekLessonTgEmail)
from json import loads

from typing import List, override, Tuple, TYPE_CHECKING
if TYPE_CHECKING:
    from users.AbstractUser import UserT


class Teacher(Generic[UserT], User):
    def __init__(self, user_id: int, name:str="Учитель", phone:Optional[str]=None,
                  info:str="Информация о пользователе отсутсвует",
                  distanceBetweenLessons:int=60,
                  minTimeToLessonForReserve:int=4, 
                  students: str = "", blockedStudents: str = ""):
        super().__init__(user_id, name, phone, info)
        self._type: UserType = UserType.TEACHER
        self._lessons: List[Lesson] = []
        self._weekLessons: List[WeekLesson] = []

        self._students : List['UserT'] = []
        self._blockedStudents : List['UserT'] = []

        ids : List[int] = []
        user: Optional['UserT'] = None
        from users.userManager import UserManager
        if len(students) != 0:
            ids = loads(students)
            for id in ids:
                user = UserManager.getUser(id)
                if user is not None:
                    self._students.append(user)
        if len(blockedStudents) != 0:
            ids = loads(blockedStudents)
            for id in ids:
                user = UserManager.getUser(id)
                if user is not None:
                    self._blockedStudents.append(user)
                

        self._distanceBetweenLessons: int= distanceBetweenLessons  # in minutes
        self._minTimeToLessonForReserve: int = minTimeToLessonForReserve # in hours
    
    def addStudentIfNeed(self, user: 'UserT'):
        if user not in self._students and user not in self._blockedStudents:
            self._students.append(user)

    def removeStudent(self, user: 'UserT'):
        if user in self._students:
            self._students.remove(user)
        elif user in self._blockedStudents:
            self._blockedStudents.remove(user)
        
    async def blockStudent(self, user: 'User'):
        if user in self._students:
            self._students.remove(cast('UserT', user))
            self._blockedStudents.append(cast('UserT', user))

            wLessons = [wLesson for wLesson in user._reservedWeekLessons
                        if wLesson.hasHim(self)]
            for wLesson in wLessons:
                await user.cancelWeekLesson(wLesson, False)
            lessons = [lesson for lesson in user._reservedLessons
                    if lesson.hasHim(self)]
            for lesson in lessons:
                await user.cancelLesson(lesson, False)
                
            from users.tgEmail import TeacherBlockedUser
            await user.sendTgEmail(TeacherBlockedUser(self))

            from menu.lessons.choiceLessonsMenu import BlockedUserMenu
            await user.openMenu(BlockedUserMenu(self))

    async def unblockStudent(self, user: 'User'):
        if user in self._blockedStudents:
            self._blockedStudents.remove(cast('UserT', user))
            self._students.append(cast('UserT', user))
            from users.tgEmail import TeacherUnblockedUser
            await user.sendTgEmail(TeacherUnblockedUser(self))
    
    def isBlockedUser(self, user: 'User') -> bool:
        return user in self._blockedStudents

    @property
    def lessons(self) -> List[Lesson]:
        return self._lessons
    
    @override
    @property
    def reservedLessons(self) -> List['AbstractLesson']:
        out: List["AbstractLesson"] = []
        for wlesson in self._reservedWeekLessons:
            out.append(wlesson)
        for lesson in self._reservedLessons:
            if lesson.type != LessonType.WEEK_GENERATED:
                out.append(lesson)
        for wlesson in self._weekLessons:
            
            if (wlesson._lastGeneratedLesson is not None and
                    wlesson.isReservedOnlyNextLesson):
                out.append(wlesson._lastGeneratedLesson)
        return out
    
    def getStudentLessons(self, student: 'UserT') -> List['AbstractLesson']:
        out: List["AbstractLesson"] = []
        for wlesson in self._reservedWeekLessons:
            if wlesson.hasHim(student):
                out.append(wlesson)
            elif (wlesson._lastGeneratedLesson is not None and
                    wlesson._lastGeneratedLesson.hasHim(student)):
                out.append(wlesson._lastGeneratedLesson)
        for lesson in self._reservedLessons:
            if lesson.type != LessonType.WEEK_GENERATED and lesson.hasHim(student):
                out.append(lesson)      
        return out
    
    @property
    def allLessons(self) -> List[Lesson]:
        return self._reservedLessons + self.lessons
    
    @property
    def allWeekLessons(self) -> List['WeekLesson']:
        return self._reservedWeekLessons + self._weekLessons

    async def startCreateLesson(self) -> None:
        await self.openMenu(createCreateLessonsMenu())
        self._event = CreateLessonEvent()
    
    async def startCreateWeekLesson(self) -> None:
        await self.openMenu(createCreateWeekLessonsMenu())
        self._event = CreateWeekLessonEvent()
        
    
    async def addLesson(self, lesson: 'AbstractLessonT') -> None:
        await lesson.addForTeacher(self)

    def removeLesson(self, lesson: 'AbstractLessonT') -> None:
        lesson.remove()

    def getDayLessonsByDate(self, year: int, month: int, day: int) -> List[Lesson]:
        out = []
        for lesson in self._lessons:
            if lesson.type.isOnDay and lesson.isThisDay(year, month, day):
                out.append(lesson)
        return out
    
    def getWeekLessonsByWeekday(self, weekday: int) -> List[WeekLesson]:
        return [weekLesson for weekLesson in self._weekLessons
                 if weekLesson._weekday == weekday]
    
    async def userReservedLesson(self, user: 'UserT', 
                                 resLesson: Lesson, sayAboutIt: bool=True) -> None:
        if resLesson not in self._lessons:
            return
        self.addStudentIfNeed(user)
        self._lessons.remove(resLesson)
        self.clearCrossLessons(resLesson)
        self._reservedLessons.append(resLesson)
        if sayAboutIt:
            await self.sendTgEmail(UserReserveLessonTgEmail(resLesson))

    def clearCrossLessons(self, resLesson: 'Lesson') -> None:
        lessons: List['Lesson'] = []
        for lesson in self._lessons:
            if lesson.isCrossLesson(resLesson):
                lesson.remove()
            else:
                lessons.append(lesson)
        self._lessons = lessons

    async def userReservedWeekLesson(self, user: 'UserT', resLesson: 'WeekLesson',
                                        sayAboutIt: bool = True)->Optional['Lesson']:
        if resLesson not in self._weekLessons:
            return None
        self.addStudentIfNeed(user)
        self._weekLessons.remove(resLesson)
        self.clearCrossWeekLessons(resLesson)
        self._reservedWeekLessons.append(resLesson)
        if sayAboutIt:
            await self.sendTgEmail(UserReserveWeekLessonTgEmail(user, resLesson))
        return resLesson.getNextNotReservedLesson()
    
    def clearCrossWeekLessons(self, resLesson: 'WeekLesson') -> None:
        wLessons: List['WeekLesson'] = []
        for wLesson in self._weekLessons:
            if wLesson.isCrossWeekLesson(resLesson):
                wLesson.remove()
            else:
                wLessons.append(wLesson)
        self._weekLessons = wLessons
    
    async def userCanceledLesson(self, user: 'User', lesson: Lesson,
                                 sayAboutIt : bool = True) -> None:
        self._reservedLessons.remove(lesson)
        self._lessons.append(lesson)
        if sayAboutIt:
            await self.sendTgEmail(CancelLessonTgEmail(user, lesson))

    async def userCanceledWeekLesson(self, user: 'User', weekLesson: 'WeekLesson',
                                     sayAboutIt : bool = True) -> None:
        self._reservedWeekLessons.remove(weekLesson)
        self._weekLessons.append(weekLesson)
        if sayAboutIt:
            await self.sendTgEmail(CancelWeekLessonTgEmail(user, weekLesson))
    
    async def cancelTeacherLesson(self, lesson: Optional[Lesson]) -> bool:
        if lesson in self._reservedLessons:
            self._reservedLessons.remove(lesson)
            if lesson._user:
                await lesson._user.teacherCanceledLesson(lesson)
                lesson._user = None
            self.removeLesson(lesson)
            return True
        return False
    
    async def cancelTeacherWeekLesson(self, weekLesson: WeekLesson) -> bool:
        if weekLesson in self._reservedWeekLessons:
            self._reservedWeekLessons.remove(weekLesson)
            if weekLesson._user is not None:
                await weekLesson._user.teacherCanceledWeekLesson(weekLesson)
                weekLesson._user = None
            weekLesson._teacher = None
            return True
        return False
    
    def removePassedLessons(self):
        for lesson in self._lessons:
            if lesson.isPassed():
                lesson.remove()
        self._lessons = [lesson for lesson in self._lessons
                          if not lesson.isPassed()]
        
        for lesson in self._reservedLessons:
            if lesson.isPassed():
                lesson.remove()
        self._reservedLessons = [lesson for lesson in self._reservedLessons
                          if not lesson.isPassed()]
        
    async def sendAboutSoonLessons(self):
        for lesson in self._reservedLessons:
            await lesson.sendIfSoon()
    
    def checkLessonToCreate(self, lesson: 'AbstractLesson') -> Tuple[bool, str]:
        return lesson.checkToCreateForTeacher(self)
    
    async def generateLessonsIfNeed(self) -> None:
        for wlesson in self._weekLessons:
            await wlesson.generateLessonForTeacherIfNeed()
        for wlesson in self._reservedWeekLessons:
            await wlesson.generateLessonForTeacherIfNeed()
    
    @override
    def getWeekLessonByLesson(self, lesson: 'Lesson') -> Optional['WeekLesson']:
        res: Optional["WeekLesson"] = super().getWeekLessonByLesson(lesson)
        if res is not None:
            return res
        for weekLesson in self._weekLessons:
            if weekLesson._lastGeneratedLesson == lesson:
                return weekLesson
        return None
    
    def getWeekLessonByID(self, id : 'int') -> Optional['WeekLesson']:
        for wLesson in self.allWeekLessons:
            if wLesson._id == id:
                return wLesson
        return None
    
    @override
    @property
    def profileInfo(self) -> str:
        return super().profileInfo + "\n" + f"""
Мин. время между уроками: {self._distanceBetweenLessons} минут
Мин. время до начала урока для записи: {self._minTimeToLessonForReserve} часов"""