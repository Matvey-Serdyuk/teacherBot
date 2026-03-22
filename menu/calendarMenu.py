from datetime import datetime
import calendar
from typing import List, TYPE_CHECKING, Callable, override, Optional, Awaitable
from menu.menuHandler import (Button, Menu, emptyFunc,
                               callButFunc, getBackButtonToPrevMenu)

if TYPE_CHECKING:
    from users.user import User

class dayCallable:
    def __init__(self, day: int, menu: 'CalendarMenu'):
        self.day = day
        self.menu = menu
    
    async def __call__(self, user: 'User'):
        await callButFunc(self.menu._dayButFunc, user, self.menu.year,
                     self.menu.month, self.day)

class CalendarMenu(Menu):
    def __init__(self, year: Optional[int] = None, month: Optional[int] = None,
                  dayButFunc: Optional[Callable[['User', int, int, int], None | Awaitable[None]]] = None,
                  checkDayFunc: Optional[Callable[[int, int, int], bool]] = None):
        self.prevMenu = None
        super().__init__([], "")
        now = datetime.now()
        self.year = year or now.year
        self.month = month or now.month
        self._dayButFunc = dayButFunc or (lambda user, x, y, z: None)
        self._checkDayFunc = checkDayFunc or (lambda x, y, z: True)
        
        self.update()

    def _generate_calendar(self) -> List[List[Button]]:
        msk_now = datetime.now()
        first_weekday, days_in_month = calendar.monthrange(self.year, self.month)

        weekday_row = [
            Button(name, f"WEEKDAY_{i}", emptyFunc)
            for i, name in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"])
        ]

        day_buttons: List[Button] = [Button("-", f"EMPTY_START_{i}", 
                                        emptyFunc)
                                        for i in range(first_weekday)]

        for day in range(1, days_in_month + 1):
            date_obj = datetime(self.year, self.month, day)
            if date_obj.date() < msk_now.date():
                day_buttons.append(Button("-", f"PAST_{day}", emptyFunc))
            else:
                tag = f"DAY_{day}.{self.month}.{self.year}"
                
                button = None
                if self._checkDayFunc(self.year, self.month, day):
                    button = Button(str(day), tag, dayCallable(day, self))
                else:
                    button = Button("-", tag, emptyFunc)
                day_buttons.append(button)

        while len(day_buttons) % 7 != 0:
            day_buttons.append(Button("-", f"EMPTY_END_{len(day_buttons)}",
                                       emptyFunc))

        rows = [weekday_row]
        for i in range(0, len(day_buttons), 7):
            rows.append(day_buttons[i:i + 7])

        nav_row = [
            Button("⬅️ Пред", f"MONTH_PREV_{self.year}_{self.month}", self._prev_month),
            Button("Сегодня", "MONTH_TODAY", self._go_today),
            Button("След ➡️", f"MONTH_NEXT_{self.year}_{self.month}", self._next_month)
        ]
        rows.append(nav_row)
        rows.append([getBackButtonToPrevMenu(self)])

        return rows
    
    def _generate_title(self):
        return f"📅 {calendar.month_name[self.month]} {self.year}"
    
    @override
    def update(self):
        self._buttons = self._generate_calendar()
        self._title = self._generate_title()

    async def _prev_month(self, user: 'User'):
        if self.month == 1:
            self.month = 12
            self.year -= 1
        else:
            self.month -= 1
        self._buttons = self._generate_calendar()
        await user.openMenu(self, False)

    async def _next_month(self, user: 'User'):
        if self.month == 12:
            self.month = 1
            self.year += 1
        else:
            self.month += 1
        self._buttons = self._generate_calendar()
        await user.openMenu(self, False)

    async def _go_today(self, user: 'User'):
        now = datetime.now()
        self.year = now.year
        self.month = now.month
        self._buttons = self._generate_calendar()
        await user.openMenu(self, False)