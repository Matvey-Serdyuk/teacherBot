from datetime import datetime
from typing import List, TYPE_CHECKING, override, cast, Optional
from menu.calendarMenu import CalendarMenu
from menu.weekMenu import WeekMenu, WEEKDAYS_RU
from menu.menuHandler import Menu, Button, getBackButtonToPrevMenu

if TYPE_CHECKING:
    from users.user import User
    from users.teacher.teacher import Teacher


async def addDateFunc(user: 'User', year: int, month: int, day: int):
    assert user._menu is not None
    date = datetime(year, month, day)
    menu: 'CreateLessonsMenu' = cast('CreateLessonsMenu', user._menu)
    if date in menu._reservedDates:
        menu._reservedDates.remove(date)
    else:
        menu._reservedDates.append(date)
    menu._title = menu._generate_title()
    await user.openMenu(menu, False)

class CreateLessonsMenu(CalendarMenu):
    def __init__(self, year: Optional[int] = None, month: Optional[int] = None):
        self._reservedDates : List['datetime'] = []
        super().__init__(year, month, addDateFunc)
    
    @override
    def _generate_title(self):
        title = ""
        title = ( "Выбранные дни: " +
        ", ".join(dt.strftime("%d.%m") for dt in self._reservedDates) )
        if len(self._reservedDates) == 0:
            title += "-"
        title += "\n"
        title += super()._generate_title()
        return title
    

async def addWeekDateFunc(user: 'User', weekday: int):
    assert user._menu is not None
    menu: 'CreateWeekLessonsMenu' = cast('CreateWeekLessonsMenu', user._menu)
    if weekday in menu._reservedWeekdays:
        menu._reservedWeekdays.remove(weekday)
    else:
        menu._reservedWeekdays.append(weekday)
    menu._title = menu._generate_title()
    await user.openMenu(menu, False)


class CreateWeekLessonsMenu(WeekMenu):
    def __init__(self):
        self._reservedWeekdays: List[int] = []
        super().__init__(addWeekDateFunc)

    @override
    def _generate_title(self) -> str:
        title = super()._generate_title()
        if len(self._reservedWeekdays) != 0:
            title += "\n" + "Выбраные дни недели: "
            for i in range(len(self._reservedWeekdays)):
                weekday = self._reservedWeekdays[i]
                title += WEEKDAYS_RU[weekday]
                if i + 1 != len(self._reservedWeekdays):
                    title += ", "
        return title

def createCreateLessonsMenu() -> CreateLessonsMenu:
    return CreateLessonsMenu()

def createCreateWeekLessonsMenu() -> CreateWeekLessonsMenu:
    return CreateWeekLessonsMenu()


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

def createChoiceCreateMenu() -> ChoiceCreateMenu:
    return ChoiceCreateMenu()
