from menu.calendarMenu import CalendarMenu
from menu.weekMenu import WeekMenu
from menu.menuHandler import (AcceptMenu, backToMenuFunc,
                               Button, getBackButtonToPrevMenu, Menu, getBackButtonToMenu)
from menu.lessons.LessonsList import LessonListMenu


from typing import TYPE_CHECKING, override, cast
if TYPE_CHECKING:
    from users.teacher.teacher import Teacher, User, AbstractLesson
    from menu.menuHandler import Menu


class ChoiceLessonsMenu(CalendarMenu):
    @staticmethod
    async def dayButFunc(user: 'User', year: int, month: int, day: int) -> None:
        assert user._menu is not None
        menu: 'ChoiceLessonsMenu' = cast('ChoiceLessonsMenu', user._menu)
        teacher: 'Teacher' = menu._teacher
        await user.openMenu(
            LessonListMenuOnDay(teacher, year, month, day))
    
    def __init__(self, teacher: 'Teacher'):
        self._teacher = teacher
        super().__init__(dayButFunc=self.dayButFunc, checkDayFunc=self.checkDayFunc)
    
    def checkDayFunc(self, year: int, month: int, day: int) -> bool:
        for lesson in self._teacher.lessons:
            if lesson.isThisDay(year, month, day):
                return True
        return False
    
class ChoiceWeekLessonsMenu(WeekMenu):
    async def dayButFunc(self, user: 'User', weekday: int):
        assert user._menu is not None
        menu: 'ChoiceWeekLessonsMenu' = cast('ChoiceWeekLessonsMenu', user._menu)
        await user.openMenu(LessonListmenuOnWeekday(self._teacher, weekday))

    def __init__(self, teacher: 'Teacher'):
        self._teacher = teacher
        super().__init__(dayFunc=self.dayButFunc, checkDayFunc=self.checkDayFunc)

    def checkDayFunc(self, weekday: int) -> bool:
        for weekLesson in self._teacher._weekLessons:
            if weekLesson._weekday == weekday:
                return True
        return False


class CallableForButLessonListMenu:
    def __init__(self, lesson: 'AbstractLesson'):
        self.lesson = lesson

    async def __call__(self, user: 'User'):
        await user.openMenu(AcceptLessonMenu(self.lesson))

class LessonListMenuOnDay(LessonListMenu):
    def __init__(self, teacher: 'Teacher', year: int, month: int, day: int):
        super().__init__(callableForBut=CallableForButLessonListMenu)
        self._teacher = teacher
        self._year = year
        self._month = month
        self._day = day

        self.update()

    @override
    def update(self):
        self.updateByLessons(
            self._teacher.getDayLessonsByDate(self._year, self._month, self._day)
            )

class LessonListmenuOnWeekday(LessonListMenu):
    def __init__(self, teacher: "Teacher", weekday: int):
        super().__init__(callableForBut=CallableForButLessonListMenu)
        self._teacher = teacher
        self._weekday = weekday
    
    @override
    def update(self):
        self.updateByLessons(self._teacher.getWeekLessonsByWeekday(self._weekday))

class AcceptLessonMenu(AcceptMenu):
    class ConfirmLesson:
        def __init__(self, lesson: 'AbstractLesson', menu: 'Menu'):
            self._lesson = lesson
            self.menu = menu

        async def __call__(self, user: 'User'):
            await user.tryReserveLesson(self._lesson)
            await backToMenuFunc(user, self.menu.prevMenu)
    
    def __init__(self, lesson: 'AbstractLesson'):
        title = "Подтвержедение записи на занятие\n\n"

        title += lesson.fullInfo
        super().__init__(title, self.ConfirmLesson(lesson, self))


class ChoiceCreateMenu(Menu):
    @staticmethod
    async def startCreateLesson(user: 'User'):
        teacher: 'Teacher' = cast('Teacher', user)
        await teacher.startCreateLesson()

    @staticmethod
    async def startCreateWeekLesson(user: 'User'):
        teacher: 'Teacher' = cast('Teacher', user)
        await teacher.startCreateWeekLesson()
    
    def __init__(self):
        self.prevMenu = None
        super().__init__([
            [Button("Создание уроков по дням", "toCreateLessons",
                     self.startCreateLesson)],
            [Button("Создание уроков по неделям", "toCreateWeekLessons", 
                    self.startCreateWeekLesson)],
            [getBackButtonToPrevMenu(self)]
        ], "Создание уроков")

class ChoiceReservedLessonsMenu(Menu):
    async def openDayLessons(self, user: 'User'):
        await user.openMenu(ChoiceLessonsMenu(self._teacher))

    async def openWeekLessons(self, user: 'User'):
        await user.openMenu(ChoiceWeekLessonsMenu(self._teacher))
    
    def __init__(self, teacher: 'Teacher'):
        self.prevMenu = None
        self._teacher = teacher
        super().__init__([
            [Button("Запись по дням (единичная)", "toCreateLessons",
                     self.openDayLessons)],
            [Button("Запись по неделям (на постоянную основу)", "toCreateWeekLessons", 
                    self.openWeekLessons)],
            [getBackButtonToPrevMenu(self)]
        ], "Создание уроков")


class BlockedUserMenu(Menu):
    def __init__(self, teacher: 'Teacher'):
        self.prevMenu = None
        from menu.mainMenu import UserMenu
        super().__init__([
            [getBackButtonToMenu(UserMenu())]
        ],
        f"Вы не можете больше записываться к этому человеку\n\n{teacher.fullInfo}")


def createChoiceReservedMenu(user: 'User', teacher: 'Teacher') -> Menu:
    if teacher.isBlockedUser(user):
        return BlockedUserMenu(teacher)
    return ChoiceReservedLessonsMenu(teacher)

    