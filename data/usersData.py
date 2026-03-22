import sqlite3

from config import DB_PATH
from users.userManager import UserManager
from typing import List, Tuple, Any
from users.user import User
from users.userType import UserType
from users.AbstractUser import AbstractUser

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from sqlite3 import Cursor
    from users.AbstractUser import UserT

tableName = "users"

def tryCreateUsersDB() -> bool:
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
                name TEXT NOT NULL,
                phone TEXT,
                info TEXT NOT NULL,
                type TEXT NOT NULL
            )
        ''')
        conn.commit()
    return True

def saveUser(cursor: 'Cursor', user: 'UserT') -> None:
    cursor.execute(f'''
                    INSERT INTO {tableName} (id, name, phone, info, type) 
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name,
                        phone=excluded.phone,
                        info=excluded.info,
                        type=excluded.type
                ''', (user._user_id, user._name, user._phone, user._info,
                      user.type.value))


def saveUsers() -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()

            for user in UserManager._users.values():
                saveUser(cursor, user)

            for aUser in UserManager._abstractUsers.values():
                saveUser(cursor, aUser)

            conn.commit()

            return True
    except sqlite3.IntegrityError:
        print(f"Произошла ошибка при попытке записать пользователя в БД\n")
        return False


def loadUsers() -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(f"""
                           SELECT * FROM {tableName}
                           WHERE type = ?
                           """, (UserType.USER.value, ))

            results: List[Tuple[Any]] = cursor.fetchall()
            
            for row in results:
                data = dict(row)
                UserManager._users[data['id']] = User(data['id'], data['name'],
                                                    data['phone'], data['info'])
                
            cursor.execute(f"""
                            SELECT * FROM {tableName}
                            WHERE type = ?
                            """, (UserType.ABSTRACT_USER.value, ))
            
            results = cursor.fetchall()

            for row in results:
                data = dict(row)
                UserManager.addAbstractUser(AbstractUser(data['name'],
                    data['info'], data['id'], data['phone']))
        
        print(f"✅ Успешно загружено {len(results)} пользователей")
        return True
    except sqlite3.OperationalError:
        # Может возникнуть, если таблицы 'users' еще нет
        print("❌ Ошибка: Таблица 'users' не найдена. Убедитесь, что setupDB() была вызвана.")
        return False
    except sqlite3.Error as e:
        print(f"❌ Ошибка БД при загрузке пользователей: {e}")
        return False

        