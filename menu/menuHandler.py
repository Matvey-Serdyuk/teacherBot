from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from inspect import iscoroutinefunction
from typing import List, Callable, TYPE_CHECKING, Any, Optional
from math import ceil
from botManager import BotManager
from enum import Enum, auto

if TYPE_CHECKING:
    from users.user import User

class Button:
    def __init__(self, text: str, tag: str, func: Callable):
        self.text = text
        self.tag = tag
        self.func = func
    
    def isIt(self, callbackData: str) -> bool:
        if self.tag == callbackData:
            return True
        return False

class Menu:
    def __init__(self, buttons: List[List[Button]], title: str):
        self._buttons = buttons
        self._title = title
        self.prevMenu : Optional['Menu'] = None

    def render_keyboard(self) -> InlineKeyboardMarkup:
        keyboard = []
        for row in self.buttons:
            new_row = [
                InlineKeyboardButton(button.text, callback_data=button.tag)
                for button in row
            ]
            keyboard.append(new_row)
        
        return InlineKeyboardMarkup(keyboard)
    
    @property
    def buttons(self):
        return self._buttons
    
    def update(self):
        pass

    def wasOpen(self, user: 'User') -> None:
        pass

class ExtraMenuType(Enum):
    BASE = auto()
    TG_EMAIL = auto()

class ExtraMenu(Menu):
    def __init__(self, buttons, title):
        super().__init__(buttons, title)
        self._message_id : int = None
        self._user : 'User' = None
    
    async def setData(self, message_id: int, user: 'User'):
        self._message_id = message_id
        self._user = user
    
    async def remove(self):
        try:
            (await BotManager.getBot().
            delete_message(chat_id=self._user._user_id,
                            message_id=self._message_id))
        except Exception:
            pass
    
    @property
    def type(self):
        return ExtraMenuType.BASE


class AcceptMenu(Menu):
    def __init__(self, title: str, func: Optional[Callable] = None):
        self.prevMenu = None
        super().__init__([
            [getConfirmButton(BackToPrevMenuCallble(self)) if not func
              else getConfirmButton(func)],
            [getBackButtonToPrevMenu(self)]
        ], title)


class InfoMenu(Menu):
    def __init__(self, title: str, menu: Optional[Menu] = None):
        self.prevMenu = None
        super().__init__([], title)
        self.updateButton(menu)
    
    def updateButton(self, menu: Optional['Menu'] = None):
        self._buttons = [[Button("Продолжить", "continue",
        BackToPrevMenuCallble(self) if not menu else ToMenuCallble(menu))]]

class ListMenu(Menu):
    def __init__(self, all_buttons: List[Button], title: str,
                 extraButtons: List[List[Button]] = [], cols: int = 1, rows: int = 6):
        super().__init__([[]], title)
        self._all_buttons = all_buttons
        self._cols = cols
        self._rows = rows
        self._extraButtons : List[List[Button]] = extraButtons
        
        self._buttons_per_page = cols * rows
        self._current_page = 0

    @property
    def _total_pages(self) -> int:
        if not self._all_buttons:
            return 1
        return ceil(len(self._all_buttons) / self._buttons_per_page)

    @property
    def buttons(self) -> List[List[Button]]:
        if self._current_page >= self._total_pages:
            self._current_page = self._total_pages - 1
        
        start_index = self._current_page * self._buttons_per_page
        end_index = start_index + self._buttons_per_page
        
        page_buttons = self._all_buttons[start_index:end_index]
        
        paged_rows = []
        for i in range(0, len(page_buttons), self._cols):
            paged_rows.append(page_buttons[i:i + self._cols])
            
        nav_row = self._get_nav_row()
        if nav_row:
            paged_rows.append(nav_row)
        
        for row in self._extraButtons:
            paged_rows.append(row)
            
        return paged_rows

    async def _go_prev(self, user: 'User') -> None:
        if self._current_page > 0:
            self._current_page -= 1
            await user.openMenu(self, False) 

    async def _go_next(self, user: 'User') -> None:
        if self._current_page < self._total_pages - 1:
            self._current_page += 1
            await user.openMenu(self, False)

    def _get_nav_row(self) -> List[Button]:
        if self._total_pages <= 1:
            return []
            
        prev_text = "⬅️ Назад" if self._current_page > 0 else " "
        
        next_text = "Вперед ➡️" if self._current_page < self._total_pages - 1 else " "

        prev_button = Button(
            prev_text, 
            "NAV_PREV",
            self._go_prev
        )
        
        status_button = Button(
            f"{(self._current_page + 1)}/{self._total_pages}", 
            "PAGE_STATUS",
            lambda user: None
        )
        
        next_button = Button(
            next_text, 
            "NAV_NEXT", 
            self._go_next
        )

        return [prev_button, status_button, next_button]
    
async def backToMenuFunc(user: 'User', menu: Optional['Menu'], endEvent: bool=True):
    if menu is None:
        return
    await user.openMenu(menu, False)
    if endEvent:
        user.endEvent()
    
class BackToPrevMenuCallble:
    def __init__(self, menu: 'Menu'):
        self._menu = menu
    
    async def __call__(self, user: 'User'):
        if self._menu.prevMenu:
            await backToMenuFunc(user, self._menu.prevMenu)
        else:
            from menu.mainMenu import createMainMenu
            await user.openMenu(createMainMenu(user))

class ToMenuCallble:
    def __init__(self, menu: 'Menu'):
        self._menu = menu
    
    async def __call__(self, user: 'User'):
        await backToMenuFunc(user, self._menu)

class openMenuCallble:
    def __init__(self, menu: 'Menu'):
        self._menu = menu

    async def __call__(self, user: 'User'):
        await user.openMenu(self._menu)


async def buttonPress(user: 'User', buttons: List[List[Button]], callbackData: str) -> None:
    flag = True
    for row in buttons:
        for button in row:
            if button.isIt(callbackData):
                await callButFunc(button.func, user)
                flag = False
    
def getBackButtonToPrevMenu(menu: 'Menu') -> Button:
    return Button("⬅️ Назад", "back", BackToPrevMenuCallble(menu))
    
def getBackButtonToMenu(menu: 'Menu') -> Button:
    return Button("⬅️ Назад", "back", ToMenuCallble(menu))

def getConfirmButton(func: Callable):
    return Button("Подтвердить", "confirm", func)

def emptyFunc(user: 'User') -> None:
    pass

def getEmptyBut() -> Button:
    return Button("Пустая кнопка", "emptyBut", emptyFunc)

async def callButFunc(func: Callable, *args: Any, **kwargs: Any) -> Any:
    if iscoroutinefunction(func):
        await func(*args, **kwargs)
        return
    
    if callable(func):
        callMethod = getattr(func, "__call__", None)
        if iscoroutinefunction(callMethod):
            await callMethod(*args, **kwargs)
            return
    
    func(*args, **kwargs)
