import sqlite3
from config import DB_PATH
from botManager import BotManager

tableName = "bot"
from typing import Tuple, Any, List, TYPE_CHECKING
if TYPE_CHECKING:
    from sqlite3 import Cursor


def tryCreateBotDataDB() -> bool:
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
                name TEXT NOT NULL UNIQUE,
                value INT NOT NULL
            )
        ''')
        conn.commit()
    return True

def saveData(cursor: 'Cursor', name: 'str', value: int):
    cursor.execute(f'''
                    INSERT INTO {tableName} (name, value) 
                    VALUES (?, ?)
                    ON CONFLICT(name) DO UPDATE SET
                        value=excluded.value
                ''', (name, value))

def saveBotData() -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()

            saveData(cursor, 'LESSON_ID', BotManager.LESSON_ID)
            saveData(cursor, 'ABSTRACT_USER_ID', BotManager.ABSTRACT_USER_ID)
            
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        print(f"Произошла ошибка при попытке записать уроки в БД\n")
        return False
    
def loadBotData() -> bool:
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(f"""
                           SELECT * FROM {tableName}
                           """)

            results: List[Tuple[Any]] = cursor.fetchall()
            for row in results:
                data = dict(row)
                if data['name'] == 'LESSON_ID':
                    BotManager.LESSON_ID = data['value']
                elif data['name'] == 'ABSTRACT_USER_ID':
                    BotManager.ABSTRACT_USER_ID = data['value']
        
        print(f"✅ Успешно загружены данные бота")
        return True
    except sqlite3.OperationalError:
        print(f"❌ Ошибка: Таблица {tableName} не найдена.")
        return False
    except sqlite3.Error as e:
        print(f"❌ Ошибка в таблице {tableName}: {e}")
        return False