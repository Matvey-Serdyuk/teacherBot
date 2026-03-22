from menu.menuHandler import (ExtraMenu, Button, ListMenu, ExtraMenuType,
                              getBackButtonToPrevMenu, Menu, backToMenuFunc)

from typing import TYPE_CHECKING, override
if TYPE_CHECKING:
    from users.user import User
    from users.tgEmail import TgEmail


class TgEmailMenu(Menu):
    class ClearEmailCallable:
        def __init__(self, menu: 'TgEmailMenu'):
            self.menu = menu
        
        async def __call__(self, user: 'User'):
            user.removeTgEmail(self.menu._email)
            await backToMenuFunc(user, self.menu.prevMenu)

    def __init__(self, email: 'TgEmail'):
        self.prevMenu = None
        self._email = email
        super().__init__([
                             [Button("Удалить",
                            "clear", self.ClearEmailCallable(self))],
                             [getBackButtonToPrevMenu(self)]
                        ], "Сообщение:\n\n" + email._text)


class TgEmailsList(ListMenu):
    class TgEmailFunc:
        def __init__(self, email: "TgEmail"):
            self.email = email
        
        async def __call__(self, user: 'User'):
            await user.openMenu(TgEmailMenu(self.email))

    async def clearAllFunc(self, user: 'User'):
        user.clearTgEmails()
        await user.openMenu(self, False)

    def __init__(self, user: 'User'):
        self.prevMenu = None
        super().__init__([], "Сообщения")

        self._user : 'User' = user
        self.update()

    @override
    def update(self):
        self._all_buttons.clear()
        self._extraButtons.clear()

        if self._user.emailsAmount != 0:
            self._extraButtons.append(
                [Button(" ", "empty", lambda user: None)]
                )
            self._extraButtons.append([Button("Удалить все сообщения", "clearAll", 
                                            self.clearAllFunc)])
        else:
            self._extraButtons.append(
                [Button("Сообщений нет", "empty", lambda user: None)])
        self._extraButtons.append([getBackButtonToPrevMenu(self)])

        for index, email in enumerate(self._user._tgEmails):
            self._all_buttons.append(
                Button(email._text, f"TgEmailsMenu_Email{index}",
                       self.TgEmailFunc(email))
            )
    

class tgEmailMessageMenu(ExtraMenu):
    class SetReadedCallable:
        def __init__(self, menu: 'ExtraMenu', email: "TgEmail"):
            self.email = email
            self.menu = menu
        
        async def __call__(self, user: 'User'):
            await user.closeExtraMenu(self.menu)
            user.removeTgEmail(self.email)

    async def openTgEmailsMenu(self, user: 'User'):
        await user.closeExtraMenu(self)
        await user.openMenu(TgEmailsList(user))

    def __init__(self, user: 'User'):
        self.prevMenu = None
        if user.emailsAmount == 1:
            super().__init__([
            [Button("Отметить прочитанным", "tgEmailMessageMenuSetReaded",
                     self.SetReadedCallable(self, user._tgEmails[0]))]
            ], user._tgEmails[0]._text)
        else:
            super().__init__([
                [Button("Просмотреть сообщения", "tgEmailMessageMenuCheckEmails",
                        self.openTgEmailsMenu)]
            ], f"У вас {user.emailsAmount} непрочитанных сообщений")
    
    @override
    async def setData(self, message_id: int, user: 'User'):
        await super().setData(message_id, user)
        for menu in user._extraMenus:
            if menu.type == ExtraMenuType.TG_EMAIL:
                await user.closeExtraMenu(menu)
                break

    @override
    @property
    def type(self):
        return ExtraMenuType.TG_EMAIL