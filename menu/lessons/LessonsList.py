from menu.menuHandler import (ListMenu, getBackButtonToPrevMenu, Button,
backToMenuFunc)


from users.userType import UserType
from typing import (TYPE_CHECKING, List, Callable, override, Optional, cast, 
                                   Awaitable)
from menu.menuHandler import Menu
from users.teacher.lesson import LessonType
if TYPE_CHECKING:
    from users.teacher.teacher import Lesson, User, Teacher, WeekLesson
    from users.AbstractUser import UserT
    from users.teacher.lesson import AbstractLessonT

class LessonListMenu(ListMenu):
    def __init__(self, lessons: List['AbstractLessonT']=[],
                  callableForBut: Optional[Callable]=None, title: str = "Список занятий"):
        self.prevMenu = None
        super().__init__(
            [], 
            title,
            [[getBackButtonToPrevMenu(self)]]
        )
        self.callableForBut = callableForBut
        self.updateByLessons(lessons)
    
    def updateByLessons(self, lessons: List['AbstractLessonT'], *args, **kwargs):
        self._all_buttons.clear()
        if len(lessons) != 0:
            lessons.sort(key=lessons[0].sortKey)
        for index, lesson in enumerate(lessons):
            button = Button(
                lesson.displayDate,
                f"LESSON_{index}", 
                (self.callableForBut(lesson, *args, **kwargs) if self.callableForBut
                  else lambda user: None)
            )
            self._all_buttons.append(button)


class UserLessonsListMenu(LessonListMenu):
    def __init__(self, user: 'UserT', callableForBut):
        super().__init__(user.reservedLessons, callableForBut)

        self._user = user
        self.update()
    
    @override
    def update(self):
        self.updateByLessons(self._user.reservedLessons)


class TeacherReservedLessonsList(LessonListMenu):
    def __init__(self, teacher: 'Teacher', callableForBut):
        super().__init__(teacher.reservedLessons, callableForBut)

        self._teacher = teacher
        self.update()

    @override
    def update(self):
        self.updateByLessons(self._teacher.reservedLessons)


class TeacherWeekLessonsList(LessonListMenu):
    def __init__(self, teacher: 'Teacher', callableForBut):
        super().__init__(teacher._weekLessons, callableForBut)

        self._teacher = teacher
        self.update()
    
    @override
    def update(self):
        self.updateByLessons(self._teacher._weekLessons)


class TeacherLessonsList(LessonListMenu):
    def __init__(self, teacher: 'Teacher', callableForBut):
        super().__init__(teacher._lessons, callableForBut)

        self._teacher = teacher
        self.update()
    
    @override
    def update(self):
        self.updateByLessons(self._teacher._lessons)


class AbstractLessonInfoMenu(Menu):
    def constructor(self, lesson: 'AbstractLessonT', user: 'User'):
        self.prevMenu = None
        self._lesson = lesson
        self._user = user

    def __init__(self, buttons, title):
        super().__init__(buttons, title)
        self._header = title

    @override
    def update(self):
        self._title = self._header + "\n\n"
        self._title += self._lesson.getFullInfo(self._user)

class LessonInfoMenu(AbstractLessonInfoMenu):
    def __init__(self, lesson: 'Lesson', user: 'User'):
        self.constructor(lesson, user)
        super().__init__(
            [
                [Button("Отменить занятие", "DELETE_LESSON",
                         goToConfirmDeleteLessonMenuCallable(lesson))],
                [getBackButtonToPrevMenu(self)]
            ], 
            "Занятие"
        )
        self.update()

class WeekLessonInfoMenu(AbstractLessonInfoMenu):
    def __init__(self, weekLesson: 'WeekLesson', user: 'User'):
        self.constructor(weekLesson, user)
        buttons = []
        if (weekLesson._lastGeneratedLesson is not None and
             not weekLesson._lastGeneratedLesson._isCanceled and
             weekLesson._lastGeneratedLesson.hasHim(user)):
            buttons.append(
                [Button("Отменить ближайшее занятие", "DELETE_NEAR_LESSON",
                goToConfirmDeleteLessonMenuCallable(weekLesson._lastGeneratedLesson))]
            )
        buttons.append([Button("Отменить регулярные занятия", "DELETE_WEEK_LESSON",
                         goToConfirmDeleteLessonMenuCallable(weekLesson))])
        buttons.append([getBackButtonToPrevMenu(self)])

        super().__init__(buttons, "Регулярное занятие")
        self.update()


def createLessonInfoMenu(lesson: 'AbstractLessonT', user: 'User'):
    if lesson.type == LessonType.DAY:
        return LessonInfoMenu(cast('Lesson', lesson), user)
    elif lesson.type == LessonType.WEEK_GENERATED:
        wlesson: Optional['WeekLesson'] = user.getWeekLessonByLesson(cast('Lesson', lesson))
        if wlesson is not None and wlesson.hasHim(user):
            return WeekLessonInfoMenu(wlesson, user)
        return LessonInfoMenu(cast('Lesson', lesson), user)
    elif lesson.type == LessonType.WEEK:
        return WeekLessonInfoMenu(cast('WeekLesson', lesson), user)
    return None


class AbstractConfirmDeleteLessonMenu(Menu):
    class ConfirmDeleteLesson:
        def __init__(self, lesson: 'AbstractLessonT', menu: 'Menu',
                      func: Callable[['User', 'AbstractLessonT', 'Menu'], Awaitable[None]]):
            self._lesson = lesson
            self._menu = menu
            self.func = func

        async def __call__(self, user: 'User') -> None:
            await self.func(user, self._lesson, self._menu)
    
    def __init__(self, lesson: 'AbstractLessonT',
                  func: Callable[['User', 'AbstractLessonT', 'Menu'], Awaitable[None]], 
                  title: str = "Вы уверены, что хотите отменить занятие?\n\n"):
        self.prevMenu = None
        super().__init__(
            [
                [Button("Отменить занятие", "CONFIRM_DELETE_LESSON",
                       self.ConfirmDeleteLesson(lesson, self, func))],
                [getBackButtonToPrevMenu(self)]
            ], title
        )


class ConfirmDeleteLessonMenu(AbstractConfirmDeleteLessonMenu):
    @staticmethod
    async def func(user: 'User', lesson: 'Lesson', menu: 'Menu'):
        if lesson._teacher is user:
            teacher: 'Teacher' = cast('Teacher', user)
            if not (await teacher.cancelTeacherLesson(lesson)):
                teacher.removeLesson(lesson)
        elif lesson._user is user:
            await user.cancelLesson(lesson)
        assert menu is not None and menu.prevMenu is not None
        await backToMenuFunc(user, menu.prevMenu.prevMenu)
        
    def __init__(self, lesson: 'Lesson'):
        super().__init__(lesson, self.func)


class ConfirmDeleteWeekLessonMenu(AbstractConfirmDeleteLessonMenu):
    @staticmethod
    async def func(user: 'User', lesson: 'WeekLesson', menu: 'Menu'):
        if lesson._teacher is user:
            teacher: 'Teacher' = cast('Teacher', user)
            if not (await teacher.cancelTeacherWeekLesson(lesson)):
                teacher.removeLesson(lesson)
                if lesson._lastGeneratedLesson is not None:
                    lesson._lastGeneratedLesson._type = LessonType.DAY
        elif lesson._user is user:
            await user.cancelWeekLesson(lesson)
        assert menu is not None and menu.prevMenu is not None
        await backToMenuFunc(user, menu.prevMenu.prevMenu)
            
    def __init__(self, lesson: 'WeekLesson'):
        super().__init__(lesson, self.func)

def createConfirmDeleteMenu(lesson: 'AbstractLessonT'):
    if lesson.type.isOnDay:
        return ConfirmDeleteLessonMenu(cast('Lesson', lesson))
    elif lesson.type == LessonType.WEEK:
        return ConfirmDeleteWeekLessonMenu(cast('WeekLesson', lesson))
    return None

class ChoiceLessonsListMenu(Menu):
    async def lessons(self, user: 'Teacher'):
        await user.openMenu(TeacherLessonsList(user, ShowInfoLessonCallable))

    async def weekLessons(self, user: 'Teacher'):
        await user.openMenu(TeacherWeekLessonsList(user, ShowInfoLessonCallable))

    async def reservedLessons(self, user: 'Teacher'):
        await user.openMenu(TeacherReservedLessonsList(user, ShowInfoLessonCallable))

    def __init__(self, teacher: 'Teacher'):
        self.prevMenu = None
        self._teacher = teacher
        super().__init__(
            [
                [Button("Список всех занятий для записи", "showListLessons",
                         self.lessons)],
                [Button("Список регулярных занятий", "showWeekLessons",
                        self.weekLessons)],
                [Button("Список ближайших занятий", "showReservedLessons",
                        self.reservedLessons)],
                [getBackButtonToPrevMenu(self)]
            ], "Список занятий"
        )

class ShowInfoLessonCallable:
    def __init__(self, lesson: 'Lesson'):
        self.lesson = lesson

    async def __call__(self, user: 'User'):
        await user.openMenu(createLessonInfoMenu(self.lesson, user))

class goToConfirmDeleteLessonMenuCallable:
    def __init__(self, lesson: 'AbstractLessonT'):
        self._lesson = lesson

    async def __call__(self, user: 'User') -> None:
        await user.openMenu(createConfirmDeleteMenu(self._lesson))


def createUsersLessonsList(user: 'User'):
    if user.type == UserType.TEACHER:
        return ChoiceLessonsListMenu(cast("Teacher", user))
    return UserLessonsListMenu(user, ShowInfoLessonCallable)