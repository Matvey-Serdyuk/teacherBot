from menu.menuHandler import Menu, Button, getBackButtonToPrevMenu
from users.userType import UserType
from menu.lessons.choiceLessonsMenu import createChoiceReservedMenu
from menu.profileMenu import createProfileMenu
from menu.lessons.LessonsList import createUsersLessonsList
from menu.tgEmailMenu import TgEmailsList
from menu.lessons.createLessonsMenu import createChoiceCreateMenu
from menu.studentsMenus.studentsMenu import StudentsMenu

from typing import TYPE_CHECKING, cast
if TYPE_CHECKING:
    from users.teacher.teacher import Teacher
    from users.user import User

async def openReserveMenu(user: 'User'):
    from users.userManager import UserManager
    assert UserManager._teacher is not None
    teacher: 'Teacher' = UserManager._teacher
    await user.openMenu(createChoiceReservedMenu(user, teacher))

async def openUserLessons(user: 'User'):
    await user.openMenu(createUsersLessonsList(user))

async def openProfileMenu(user: 'User'):
    await user.openMenu(createProfileMenu(user))

async def openTgEmailsMenu(user: 'User'):
    await user.openMenu(TgEmailsList(user))

class UserMenu(Menu):
    def __init__(self):
        super().__init__(
            [
                [
                Button("Записаться", "book_appointment", openReserveMenu),
                Button("Мои записи", "my_appointments", openUserLessons),
                ],

                [
                Button("Профиль", "about_me", openProfileMenu),
                Button("Сообщения", "tgEmails", openTgEmailsMenu)
                ]
            ],
            "Главное меню"
        )


def isTeacher(user: 'User') -> bool:
    return user.type == UserType.TEACHER

async def notTeacherError(user: 'User'):
    error_message = f"ОШИБКА: Пользователь {user._user_id} не является преподавателем и не может создавать занятия."
    print(error_message)
    
    await user.sendMessage(f"У вас нет прав для создания занятий." \
    " Эта функция доступна только преподавателям.\n {error_message}")

async def openChoiceCreateMenu(user: 'User') -> None:    
    if isTeacher(user):
        teacher: 'Teacher' = cast('Teacher', user)
        await teacher.openMenu(createChoiceCreateMenu())
    else:
        await notTeacherError(user)  

async def myLessons(user: 'User'):
    if isTeacher(user):
        teacher: 'Teacher' = cast('Teacher', user)
        await teacher.openMenu(createUsersLessonsList(teacher))
    else:
        await notTeacherError(user)

async def openStudentsMenu(user: 'User'):
    if isTeacher(user):
        teacher: 'Teacher' = cast('Teacher', user)
        await teacher.openMenu(StudentsMenu(teacher))
    else:
        await notTeacherError(user)


class TeacherMenu(Menu):
    def __init__(self):
        super().__init__(
            [
                [
                Button("Добавить запись", "create_appointments", openChoiceCreateMenu),
                Button("Мои записи", "my_appointments", myLessons)
                ],

                [
                Button("Профиль", "about_me", openProfileMenu),
                Button("Сообщения", "tgEmails", openTgEmailsMenu)
                ],

                [Button("Ученики", "student", openStudentsMenu)]
            ],
            "Главное меню"
        )

def createMainMenu(user: 'User') -> Menu:
    if user.type == UserType.TEACHER:
        return TeacherMenu()
    
    return UserMenu()