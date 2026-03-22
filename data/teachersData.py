import sqlite3
from json import dumps

from config import DB_PATH
from users.userManager import UserManager
from typing import List, Tuple, Any
from users.teacher.teacher import Teacher
from users.userType import UserType

from data.usersData import tableName as usersTableName, saveUser
tableName = "teachers"


def tryCreateTeacherDB() -> bool:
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
                distanceBetweenLessons INTEGER NOT NULL,
                minTimeToLessonForReserve INTEGER NOT NULL,
                students TEXT NOT NULL,
                blockedStudents TEXT NOT NULL
            )
        ''')
        conn.commit()
    return True


def getIdsStudents(teacher: 'Teacher') -> List[int]:
    return [student._user_id for student in teacher._students]

def getIdsBlockedStudents(teacher: 'Teacher') -> List[int]:
    return [student._user_id for student in teacher._blockedStudents]


def saveTeachers() -> bool:
    assert UserManager._teacher is not None
    teacher: 'Teacher' = UserManager._teacher
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()

            cursor.execute(f'''
                INSERT INTO {tableName} (id, distanceBetweenLessons,
                  minTimeToLessonForReserve, students, blockedStudents) 
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    distanceBetweenLessons=excluded.distanceBetweenLessons,
                    minTimeToLessonForReserve=excluded.minTimeToLessonForReserve,
                    students=excluded.students,
                    blockedStudents=excluded.blockedStudents
            ''', (teacher._user_id, teacher._distanceBetweenLessons,
                  teacher._minTimeToLessonForReserve, 
                  dumps(getIdsStudents(teacher)),
                  dumps(getIdsBlockedStudents(teacher))))
            
            saveUser(cursor, teacher)

            conn.commit()
            return True
    except sqlite3.IntegrityError:
        print(f"❌ Произошла ошибка при попытке записать пользователя в БД\n")
        return False


def loadTeachers() -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(f"""SELECT * FROM {usersTableName}
                           WHERE type = ?""",
                           (UserType.TEACHER.value, ))

            results = cursor.fetchall()

            userData = dict(results[0])

            cursor.execute(f"""SELECT * FROM {tableName}
                           WHERE id = ?""",
                           (userData['id'], ))

            results = cursor.fetchall()

            teacherData = dict(results[0])

            UserManager._teacher = Teacher(userData['id'], userData['name'],
                userData['phone'], userData['info'],
                teacherData['distanceBetweenLessons'],
                teacherData['minTimeToLessonForReserve'],
                teacherData['students'], teacherData['blockedStudents'])
            UserManager._users[UserManager._teacher._user_id] = UserManager._teacher
            print(f"✅ Данные учителей загружены")
            return True
    except sqlite3.OperationalError:
        print("❌ Ошибка: Таблица 'teacher' не найдена.")
        return False
    except sqlite3.Error as e:
        print(f"❌ Ошибка БД при загрузке учителя: {e}")
        return False

        