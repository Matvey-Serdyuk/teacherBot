from users.userManager import UserManager
from typing import TYPE_CHECKING, List
if TYPE_CHECKING:
    from users.teacher.lesson import Teacher
    from telegram.ext import ContextTypes

async def checkLessons(context:  'ContextTypes.DEFAULT_TYPE'):
    teachers: List['Teacher'] = UserManager.getAllTeachers()

    for teacher in teachers:
        await teacher.sendAboutSoonLessons()
        teacher.removePassedLessons()
        await teacher.generateLessonsIfNeed()