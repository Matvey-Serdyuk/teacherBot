from config import ADMIN_ID
from typing import Dict
from users.teacher.teacher import Teacher
from users.user import User
from typing import TYPE_CHECKING, List, Optional, cast
if TYPE_CHECKING:
    from users.AbstractUser import UserT
    from users.AbstractUser import AbstractUser

class UserManager:
    _users: Dict[int, 'User'] = {}
    _abstractUsers: Dict[int, 'AbstractUser'] = {}
    _teacher: Optional[Teacher] = None

    @classmethod
    def init(cls):
        from data.dataManager import (
        tryCreateUsersDB, tryCreateLessonsDB, tryCreateTeacherDB, tryCreateBotDataDB,
        loadUsers, loadTeachers, loadLessons, saveTeachers, loadBotData)

        if not tryCreateBotDataDB():
            loadBotData()
        if not tryCreateUsersDB():
            loadUsers()
        if not tryCreateTeacherDB():
            loadTeachers()
        else:
            teacher: 'Teacher' = Teacher(ADMIN_ID)
            cls._users[ADMIN_ID] = teacher
            cls._teacher = teacher
            saveTeachers()
        if not tryCreateLessonsDB():
            loadLessons()


    @classmethod
    def getUser(cls, user_id: int) -> Optional['UserT']:
        if user_id is None:
            return None
    
        if user_id in cls._users:
            return cast('UserT', cls._users[user_id])
        if user_id in cls._abstractUsers:
            return cast('UserT', cls._abstractUsers[user_id])
        
        new_user: Optional['User'] = None
        if ADMIN_ID == user_id:
            new_user = cast('User', Teacher(user_id))
        else:
            new_user = User(user_id)
        assert new_user is not None
        cls._users[user_id] = new_user
        return cast('UserT', new_user)
    
    @classmethod
    def getAllTeachers(cls) -> List['Teacher']:
        assert cls._teacher is not None
        return [cls._teacher]
    
    @classmethod
    async def onStartup(cls, application):
        for key in cls._users:
            await cls._users[key].sendMessage("""Произошла перезагрузка бота,
прошлые меню не функционируют. Используйте /start""")
    
    @classmethod
    def addAbstractUser(cls, user: 'AbstractUser'):
        cls._abstractUsers[user._user_id] = user