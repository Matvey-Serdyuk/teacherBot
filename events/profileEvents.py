from events.textMessageEvents import TextMessageEvent
from typing import TYPE_CHECKING, override, cast, Optional, Generic
from menu.menuHandler import Menu, getBackButtonToPrevMenu, InfoMenu
from users.userType import UserType
from users.AbstractUser import UserT
if TYPE_CHECKING:
    from users.user import User
    from users.teacher.teacher import Teacher

class EditProfileMenu(Menu):
    def __init__(self, title: str, event: TextMessageEvent):
        self.prevMenu = None
        super().__init__([
            [getBackButtonToPrevMenu(self)]
        ], title)
        self.event = event

    @override
    def wasOpen(self, user: 'User') -> None:
        super().wasOpen(user)
        user._event = self.event
    
    

class EditedInfoMenu(InfoMenu):
    def __init__(self, title: str, changedUser: 'UserT', isFirst: bool=False):
        from menu.profileMenu import createProfileMenu
        from menu.mainMenu import createMainMenu
        self.prevMenu = None
        #super().__init__(title,
        #    createMainMenu(changedUser) if isFirst
        #    else createProfileMenu(changedUser))
        super().__init__(title, None)
    
    @override
    def wasOpen(self, user: 'User'):
        assert self.prevMenu is not None and self.prevMenu.prevMenu is not None
        self.updateButton(self.prevMenu.prevMenu.prevMenu)


class EditNameEvent(Generic[UserT], TextMessageEvent):
    def __init__(self, changedUser : Optional['UserT'] = None):
        self._changedUser : Optional['UserT'] = changedUser
        super().__init__()
    
    @override
    async def event(self, user: 'User', text: str):
        if self._changedUser is None:
            self._changedUser = cast('UserT', user)
        
        if len(text) <= 64:
            self._changedUser._name = text
            await user.openMenu(
                EditedInfoMenu(f"Имя в боте обновлено на {text}",
                                self._changedUser)
            )
        else:
            await user.openMenu(
                EditedInfoMenu("Имя должно быть меньше 65 символов .-.",
                                self._changedUser)
            )
        user.endEvent(self)


class EditInfoEvent(Generic[UserT], TextMessageEvent):
    def __init__(self, isFirst=False, changedUser: Optional['UserT'] = None):
        self.isFirst = isFirst
        self._changedUser = changedUser
        super().__init__()

    @override
    async def event(self, user: 'User', text: str):
        if self._changedUser is None:
            self._changedUser = cast('UserT', user)
        self._changedUser._info = text
        await user.openMenu(
            EditedInfoMenu(
                f"✅ Информация обновлена!\n{text}", self._changedUser, self.isFirst
            )
        )
        user.endEvent(self)

class EditDistanceBetweenLessonsEvent(TextMessageEvent):
    @override
    async def event(self, user: 'User', text: str):
        if user.type != UserType.TEACHER:
            return
        teacher: 'Teacher' = cast('Teacher', user)
        try:
            minutes = int(text)
            if minutes < 0:
                await user.openMenu(
                    EditedInfoMenu("Число не может быть отрицательным", user)
                    )
            teacher._distanceBetweenLessons = minutes
            await user.openMenu(EditedInfoMenu(
                f"✅ Минимальное расстояние между уроками теперь: {text}", user)
            )
        except ValueError:
            await user.openMenu(EditedInfoMenu(f"{text} не является числом", user))
    

class EditMinTimeToLessonForReserveEvent(TextMessageEvent):
    @override
    async def event(self, user: 'User', text: str):
        if user.type != UserType.TEACHER:
            return
        teacher: 'Teacher' = cast('Teacher', user)
        try:
            hours = int(text)
            if hours < 0:
                await user.openMenu(
                    EditedInfoMenu("Число не может быть отрицательным", user)
                    )
            teacher._minTimeToLessonForReserve = hours
            await user.openMenu(EditedInfoMenu(
                f"✅ Минимальное время до урока для регистрации теперь: {text}",
                user)
            )
        except ValueError:
            await user.openMenu(EditedInfoMenu(f"{text} не является числом", user))


def createEditInfoMenu(changedUser: 'UserT', isFirst: bool = False) -> EditProfileMenu:
    title = "?.-.!"
    if (changedUser.type == UserType.USER or
            changedUser.type == UserType.ABSTRACT_USER):
        title = """
Напишите немного о целях занятий. Примеры:
\"9 класс подготовка к ОГЭ по математике\"
\"7 класс повышение успеваемости\"
\"8 класс подготовка к ВПР\"
                """
    elif changedUser.type == UserType.TEACHER:
        title = ("Напишите немного о себе. Например:\n" +
                "Репетитор по математике и информатике")
    return EditProfileMenu(title, EditInfoEvent(isFirst, changedUser))


def createEditNameMenu(changedUser: Optional['UserT'] = None) -> EditProfileMenu:
    return EditProfileMenu("Напишите имя для отображения в боте",
                            EditNameEvent(changedUser))

def createEditDisBetweenLesMenu():
    return EditProfileMenu("Напишите желаемое время между уроками в минутах"+
                           "(В случаи записи на урок удалятся рядом стоящие)",
                             EditDistanceBetweenLessonsEvent())

def createEditMinTimeToLesForResMenu():
    return EditProfileMenu("Напишите минимальное время в часах до начала занятия," +
                        "при котором разрешается запись (если время до начала занятия," +
                        "на которое еще никто не записался, будет меньше заданного " +
                        "оно удалится)", EditMinTimeToLessonForReserveEvent())