from typing import List, Callable, TYPE_CHECKING, override, Optional, Awaitable
from menu.menuHandler import (Button, Menu, emptyFunc, callButFunc,
                               getBackButtonToPrevMenu)

if TYPE_CHECKING:
    from users.user import User


WEEKDAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


class WeekdayCallable:
    def __init__(self, weekday: int, menu: 'WeekMenu'):
        self.weekday = weekday
        self.menu = menu

    async def __call__(self, user: 'User'):
        await callButFunc(self.menu._dayFunc, user, self.weekday)


class WeekMenu(Menu):
    def __init__(self,
                 dayFunc: Optional[Callable[['User', int], None | Awaitable[None]]] = None,
                 checkDayFunc: Optional[Callable[[int], bool]] = None):
        self.prevMenu = None
        self._dayFunc = dayFunc or (lambda user, weekday: None)
        self._checkDayFunc = checkDayFunc or (lambda weekday: True)

        super().__init__([], "")
        self.update()

    def _generate_buttons(self) -> List[List[Button]]:
        row = []

        for weekday, name in enumerate(WEEKDAYS_RU):
            tag = f"WEEKDAY_{weekday}"

            if self._checkDayFunc(weekday):
                callback = WeekdayCallable(weekday, self)
                button = Button(name, tag, callback)
            else:
                button = Button("-", tag, emptyFunc)

            row.append(button)

        rows = [row]

        # Кнопка назад
        rows.append([getBackButtonToPrevMenu(self)])

        return rows

    def _generate_title(self):
        return "📅Недельное меню"

    @override
    def update(self):
        self._buttons = self._generate_buttons()
        self._title = self._generate_title()
