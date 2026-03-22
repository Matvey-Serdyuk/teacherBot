from events.abstractEvents import TextMessageEvent
from users.userType import UserType
from menu.lessons.createLessonsMenu import CreateLessonsMenu, CreateWeekLessonsMenu
from menu.menuHandler import (Menu, Button, backToMenuFunc)
from users.teacher.lesson import createLessons, createWeekLessons

from typing import TYPE_CHECKING, List, cast
if TYPE_CHECKING:
      from users.teacher.teacher import Teacher
      from users.user import User
      from users.teacher.lesson import AbstractLessonT
      


def getCreateLessonsText(lessons: List["AbstractLessonT"], errors: List[str]) -> str:
    text = ""
    if len(lessons) != 0:
        text += "Заданы уроки на даты:\n"
    for lesson in lessons:
        text += lesson.displayDate + "\n"
    if (len(errors) > 0):
        text += "\nПри создании уроков произошли ошибки:\n"
        for error in errors:
            text += (error + "\n")
    return text

class ContinueCallable():
        def __init__(self, menu: 'Menu'):
            self.menu = menu

        async def __call__(self, user: 'User'):
            await backToMenuFunc(user, self.menu, False)


class CreateLessonEvent(TextMessageEvent):
    async def event(self, user: 'User', text: str) -> None:
        if user.type != UserType.TEACHER:
            return
        teacher: 'Teacher' = cast('Teacher', user)
        if not isinstance(teacher._menu, CreateLessonsMenu):
            return
        menu : CreateLessonsMenu = teacher._menu
        lessons, errors = createLessons(menu._reservedDates, text, teacher)

        for lesson in lessons:
            await teacher.addLesson(lesson)
        text = getCreateLessonsText(lessons, errors)

        menu._reservedDates.clear()
        self._title = menu._generate_title()
        infoMenu = Menu([
        [
            Button("Продолжить", "continue", ContinueCallable(menu))
        ]
        ], text)
        await teacher.openMenu(infoMenu, False)


class CreateWeekLessonEvent(TextMessageEvent):
    async def event(self, user: 'User', text: str):
        assert user._menu is not None
        if user.type != UserType.TEACHER:
            return
        teacher: 'Teacher' = cast('Teacher', user)
        if not isinstance(teacher._menu, CreateWeekLessonsMenu):
            return
        menu: "CreateWeekLessonsMenu" = cast('CreateWeekLessonsMenu', user._menu)
        lessons, errors = createWeekLessons(menu._reservedWeekdays, text, teacher)

        text = getCreateLessonsText(lessons, errors)
        for lesson in lessons:
            await teacher.addLesson(lesson)

        menu._reservedWeekdays.clear()
        self._title = menu._generate_title()
        infoMenu = Menu([
        [
            Button("Продолжить", "continue", ContinueCallable(menu))
        ]
        ], text)
        await teacher.openMenu(infoMenu, False)