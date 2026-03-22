from menu.menuHandler import Menu, Button, getBackButtonToPrevMenu
from events.profileEvents import (createEditInfoMenu, createEditNameMenu,
createEditDisBetweenLesMenu, createEditMinTimeToLesForResMenu)
from users.userType import UserType
from typing import TYPE_CHECKING, cast
if TYPE_CHECKING:
    from users.user import User
    from users.AbstractUser import UserT

async def goBack(user: 'User'):
    from menu.mainMenu import createMainMenu
    await user.openMenu(createMainMenu(user))

async def editInfo(user: 'User'):
    await user.openMenu(createEditInfoMenu(user))

async def editName(user: 'User'):
    await user.openMenu(createEditNameMenu())

class EditInfoCallable:
    def __init__(self, changedUser: 'UserT'):
        self._changedUser = changedUser
    
    async def __call__(self, user: 'User'):
        await user.openMenu(createEditInfoMenu(self._changedUser))

class EditNameCallable:
    def __init__(self, changedUser: 'UserT'):
        self._changedUser = changedUser
    
    async def __call__(self, user: 'User'):
        await user.openMenu(createEditNameMenu(self._changedUser))

async def editDistanceBetweenLessons(user: 'User'):
    await user.openMenu(createEditDisBetweenLesMenu())

async def editMinTimeToLessonForReserve(user: 'User'):
    await user.openMenu(createEditMinTimeToLesForResMenu())

class ProfileMenu(Menu):
    def __init__(self, user: 'User'):
        self.prevMenu = None
        buttons = []
        buttons.append([Button("Редактировать информацию", "editInfo", editInfo)])
        buttons.append([Button("Редактировать имя", "editName", editName)])

        if user.type == UserType.TEACHER:
            buttons.append([Button("Редактировать время занятий",
            "editDistanceBetweenLessons", editDistanceBetweenLessons)])

            buttons.append([Button("Редактировать мин. время до урока для записи",
            "editMinTimeToLessonForReserve", editMinTimeToLessonForReserve)])

        buttons.append([getBackButtonToPrevMenu(self)])

        super().__init__(buttons, f"👤 Ваш профиль:\n\n{user.profileInfo}")



def createProfileMenu(user: 'UserT'):
    from menu.studentsMenus.studentMenu import StudentProfile
    
    if user.type == UserType.ABSTRACT_USER:
        return StudentProfile(user)
    return ProfileMenu(cast('User', user))