from data.usersData import saveUsers, loadUsers, tryCreateUsersDB
from data.teachersData import saveTeachers, loadTeachers, tryCreateTeacherDB
from data.lessonsData import saveLessons, loadLessons, tryCreateLessonsDB
from data.botData import saveBotData, loadBotData, tryCreateBotDataDB

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from telegram.ext import ContextTypes

async def saveAll(context:  'ContextTypes.DEFAULT_TYPE') -> bool:
    if not saveBotData():
        return False
    if not saveUsers():
        return False
    if not saveTeachers():
        return False
    if not saveLessons():
        return False
    print(f"✅ Все успешно сохранено в БД")
    return True


async def loadAll(context: 'ContextTypes') -> bool:
    if not loadBotData():
        return False
    if not loadUsers():
        return False
    if not loadTeachers():
        return False
    if not loadLessons():
        return False
    return True