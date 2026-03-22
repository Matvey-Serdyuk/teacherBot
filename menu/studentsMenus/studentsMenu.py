from menu.menuHandler import (ListMenu, Menu, Button, getBackButtonToPrevMenu,
backToMenuFunc, getEmptyBut)

from menu.studentsMenus.studentMenu import StudentMenu
from typing import TYPE_CHECKING, override, List, cast
from users.userType import UserType
from users.AbstractUser import AbstractUser
if TYPE_CHECKING:
    from users.teacher.teacher import Teacher, User

class StudentsMenu(ListMenu):
    class StudCallable:
        def __init__(self, teacher: 'Teacher', student: 'User'):
            self._student = student
            self._teacher = teacher
        
        async def __call__(self, user: 'User'):
            await user.openMenu(StudentInfoMenu(self._teacher, self._student))
    
    def __init__(self, teacher: 'Teacher'):
        self.prevMenu = None
        super().__init__([], "Ученики", [
            [Button("Заблокированные", "getBlockedStudents", self.switch)],
            [Button("Добавить ученика", "addStudent", self.addStudent)],
            [getBackButtonToPrevMenu(self)]
        ])
        self._switchBut : 'Button' = self._extraButtons[0][0]
        self._teacher = teacher
        self._isBlockedUser = False

    async def switch(self, user: 'User'):
        self._isBlockedUser = self._isBlockedUser ^ True
        await user.openMenu(self, False)

    async def addStudent(self, user: 'User'):
        teacher: 'Teacher' = cast('Teacher', user)
        abstractUser = AbstractUser()
        teacher.addStudentIfNeed(abstractUser)
        await user.openMenu(self, False)

    @override
    def update(self):
        if self._isBlockedUser:
            self._title = "Заблокированные ученики"
            self._switchBut.text = "Активные"
        else:
            self._title = "Активные ученики"
            self._switchBut.text = "Заблокированные"
        students : List['User'] = (self._teacher._blockedStudents if
                                    self._isBlockedUser else self._teacher._students)
        self._all_buttons.clear()
        for ind, user in enumerate(students):   
            self._all_buttons.append(Button(user._name, f"User_{ind}", 
                                            self.StudCallable(self._teacher, user)))
        if len(self._all_buttons) != 0:
            self._all_buttons.append(Button(" ", "Empty", lambda user: None))
            


class StudentInfoMenu(Menu):
    class confirmBlockCallable:
        def __init__(self, student: 'User'):
            self._student = student

        async def __call__(self, user: 'User'):
            await user.openMenu(ConfirmBlockUserMenu(self._student))
    
    class confirmUnblockCallable:
        def __init__(self, student: 'User'):
            self._student = student
        
        async def __call__(self, user: 'User'):
            await user.openMenu(ConfirmUnblockUserMenu(self._student))

    class ConfirmRemoveCallable:
        def __init__(self, student: 'User'):
            self._student = student
        
        async def __call__(self, user: 'User'):
            if user.type == UserType.TEACHER:
                await user.openMenu(ConfirmRemoveUserMenu(
                    cast('Teacher', user), self._student))
    
    async def openStudentMenu(self, user: 'User'):
        await user.openMenu(StudentMenu(self._teacher, self._student))

    def __init__(self, teacher: 'Teacher', student: 'User'):
        self.prevMenu = None
        self.blockBut = Button("Заблокировать", "blockUser",
                                self.confirmBlockCallable(student))
        self.unblockBut = Button("Разблокировать", "unblockUser",
                                  self.confirmUnblockCallable(student))
        
        buttons: List[List['Button']] = []
        if student.type != UserType.ABSTRACT_USER:
            buttons.append([getEmptyBut()])
        buttons.append([Button("Удалить из списка", 'DeleteFromList',
                     self.ConfirmRemoveCallable(student))])
        buttons.append([Button("Меню ученика", "StudentMenu", self.openStudentMenu)])
        buttons.append([getBackButtonToPrevMenu(self)])
        super().__init__(buttons, f"Информация об ученике\n\n {student.fullInfo}")
        self._student : 'User' = student
        self._teacher : 'Teacher' = teacher

    @override
    def update(self):
        if self._student.type == UserType.ABSTRACT_USER:
            return
        
        if not self._teacher.isBlockedUser(self._student):
            self._buttons[0][0] = self.blockBut
        else:
            self._buttons[0][0] = self.unblockBut


class ConfirmBlockUserMenu(Menu):
    class BlockCallable:
        def __init__(self, student: 'User', menu: 'Menu'):
            self._student = student
            self._menu = menu
        
        async def __call__(self, user: 'User'):
            teacher : 'Teacher' = cast("Teacher", user)
            await teacher.blockStudent(self._student)
            await backToMenuFunc(user, self._menu.prevMenu)

    def __init__(self, student: 'User'):
        self.prevMenu = None
        super().__init__([
            [Button("Заблокировать", 'confirmBlockUser', 
                    self.BlockCallable(student, self))],
            [getBackButtonToPrevMenu(self)]
            ], f"Вы уверены что хотите заблокировать {student._name}?")


class ConfirmUnblockUserMenu(Menu):
    class unBlockCallable:
        def __init__(self, student: 'User', menu: 'Menu'):
            self._student = student
            self._menu = menu
        
        async def __call__(self, user: 'User'):
            teacher : 'Teacher' = cast("Teacher", user)
            await teacher.unblockStudent(self._student)
            await backToMenuFunc(user, self._menu.prevMenu)

    def __init__(self, student: 'User'):
        self.prevMenu = None
        super().__init__([
            [Button("Разблокировать", 'confirmUnBlockUser', 
                    self.unBlockCallable(student, self))],
            [getBackButtonToPrevMenu(self)]
            ], f"Вы уверены что хотите разблокировать {student._name}?")


class ConfirmRemoveUserMenu(Menu):
    class RemoveCallable:
        def __init__(self, student: 'User', menu: 'Menu'):
            self._student = student
            self._menu = menu
        
        async def __call__(self, user: 'User'):
            teacher : 'Teacher' = cast("Teacher", user)
            teacher.removeStudent(self._student)
            assert self._menu.prevMenu is not None
            await backToMenuFunc(user, self._menu.prevMenu.prevMenu)

    def __init__(self, teacher: 'Teacher', student: 'User'):
        self.prevMenu = None
        text = f"Вы уверены что хотите удалить из списка {student._name}?"
        if teacher.isBlockedUser(student):
            text += " (Он также будет разблокирован)"
        super().__init__([
            [Button("Удалить", 'confirmUnBlockUser', 
                    self.RemoveCallable(student, self))],
            [getBackButtonToPrevMenu(self)]
            ], text)