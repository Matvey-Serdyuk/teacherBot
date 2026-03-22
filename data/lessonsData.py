from datetime import datetime, time
import sqlite3
from json import dumps, loads

from config import DB_PATH
from users.userManager import UserManager
from typing import TYPE_CHECKING, List, Tuple, Any, Optional
from users.teacher.teacher import Lesson, WeekLesson
from users.teacher.teacher import LessonType
if TYPE_CHECKING:
    from users.user import User
    from users.teacher.teacher import Teacher
    from datetime import time
    from users.AbstractUser import UserT

tableName = "lessons"


def tryCreateLessonsDB() -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT name FROM sqlite_master
            WHERE type='table' AND name=?
            """, (tableName,)
        )

        exists = cursor.fetchone() is not None
        if exists:
            return False
        
        cursor.execute(f'''
            CREATE TABLE {tableName} (
                id INTEGER PRIMARY KEY UNIQUE,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                id_teacher INTEGER,
                id_user INTEGER,
                id_generated INTEGER
            )
        ''')
        conn.commit()
    return True

def saveGeneratedLesson(cursor : sqlite3.Cursor, wLesson : 'WeekLesson') -> None:
    genLesson : Optional['Lesson'] = wLesson._lastGeneratedLesson
    if genLesson is None:
        return
    cursor.execute(f'''
                INSERT INTO {tableName} (id, date, type, id_teacher, id_user, id_generated) 
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (genLesson._id,
                genLesson._date.isoformat(" "),
                genLesson.type.value,
                genLesson._teacher._user_id if genLesson._teacher else None, 
                genLesson._user._user_id if genLesson._user else None,
                wLesson._id))

def saveWeekLesson(cursor : sqlite3.Cursor, wLesson : 'WeekLesson') -> None:
    date : Tuple[int, str] = (wLesson._weekday, wLesson._time.isoformat())
    cursor.execute(f'''
                INSERT INTO {tableName} (id, date, type, id_teacher, id_user) 
                VALUES (?, ?, ?, ?, ?)
            ''', (wLesson._id,
                dumps(date),
                wLesson.type.value,
                wLesson._teacher._user_id if wLesson._teacher else None, 
                wLesson._user._user_id if wLesson._user else None))
    
def saveLesson(cursor : sqlite3.Cursor, lesson : 'Lesson') -> None:
    cursor.execute(f'''
            INSERT INTO {tableName} (id, date, type, id_teacher, id_user) 
            VALUES (?, ?, ?, ?, ?)
        ''', (lesson._id, 
              lesson._date.isoformat(" "),
              lesson.type.value,
              lesson._teacher._user_id if lesson._teacher else None, 
              lesson._user._user_id if lesson._user else None))
    

def saveLessons() -> bool:
    assert UserManager._teacher is not None
    teacher: 'Teacher' = UserManager._teacher
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()

            cursor.execute(f'''DELETE FROM {tableName}''')

            for wLesson in teacher.allWeekLessons:
                saveGeneratedLesson(cursor, wLesson)
                saveWeekLesson(cursor, wLesson)

            for lesson in teacher.allLessons:
                if lesson.type != LessonType.WEEK_GENERATED:
                    saveLesson(cursor, lesson)

            conn.commit()

        return True
    except sqlite3.IntegrityError:
        print(f"Произошла ошибка при попытке записать уроки в БД\n")
        return False
    
def loadLesson(lesson: 'Lesson[UserT]') -> None:
    assert lesson._teacher is not None
    teacher: 'Teacher' = lesson._teacher
    user: Optional['UserT'] = lesson._user
    if lesson.isReserved:
        assert user is not None
        teacher._reservedLessons.append(lesson)
        user._reservedLessons.append(lesson)
    else:
        teacher._lessons.append(lesson)

def loadWeekLesson(wLesson: 'WeekLesson[UserT]'):
    assert wLesson._teacher is not None
    teacher: 'Teacher' = wLesson._teacher
    user: Optional['UserT'] = wLesson._user
    if wLesson.isReserved:
        assert user is not None
        teacher._reservedWeekLessons.append(wLesson)
        user._reservedWeekLessons.append(wLesson)
    else:
        teacher._weekLessons.append(wLesson)


def loadLessons() -> bool:
    assert UserManager._teacher is not None
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            teacher: 'Teacher' = UserManager._teacher
            
            cursor.execute(f"""SELECT * FROM {tableName}
                           WHERE type = ?""", (LessonType.WEEK.value,))

            results = cursor.fetchall()
            
            for row in results:
                id, date, type, teacher_id, user_id, generated_id = row
                user = UserManager.getUser(user_id)
                
                date = loads(date) # List[int, 'time']
                wLesson: 'WeekLesson' = WeekLesson(date[0],
                    time.fromisoformat(date[1]), teacher, user, id)
                loadWeekLesson(wLesson)

            cursor.execute(f"""SELECT * FROM {tableName}
                            WHERE type <> ?""", (LessonType.WEEK.value,))
            
            results = cursor.fetchall()

            for row in results:
                id, date, type, teacher_id, user_id, generated_id = row
                user = UserManager.getUser(user_id)

                lesson : 'Lesson' = Lesson(
                    datetime.fromisoformat(date),
                    teacher=teacher,
                    user=user,
                    id=id
                )

                if generated_id is not None:
                    owLesson : Optional['WeekLesson'] = (teacher.getWeekLessonByID
                                                        (generated_id))
                    
                    if owLesson is not None:
                        lesson._type = LessonType.WEEK_GENERATED
                        owLesson._lastGeneratedLesson = lesson

                loadLesson(lesson)

        
        print(f"✅ Успешно загружено {len(results)} Уроков")
        return True
    except sqlite3.OperationalError as e:
        print(f"❌ Ошибка: в Таблице 'lessons': {e}")
        return False
    except sqlite3.Error as e:
        print(f"❌ Ошибка БД при загрузке уроков: {e}")
        return False
    

        