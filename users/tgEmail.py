from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from users.teacher.lesson import Lesson, WeekLesson
    from users.AbstractUser import UserT
    from users.teacher.teacher import Teacher, User

class TgEmail:
    def __init__(self, text: str):
        self._text = text

class TeacherBlockedUser(TgEmail):
    def __init__(self, teacher: 'Teacher'):
        text = f"{teacher._name} заблокировал вас"
        super().__init__(text)

class TeacherUnblockedUser(TgEmail):
    def __init__(self, teacher: 'Teacher'):
        text = f"{teacher._name} разблокировал вас"
        super().__init__(text)

class LessonSoonTgEmail(TgEmail):
    def __init__(self, user: 'UserT', lesson: 'Lesson'):
        text = "Скоро начнется занятие:\n\n" + lesson.getFullInfo(user)
        super().__init__(text)


class UserReserveLessonTgEmail(TgEmail):
    def __init__(self, lesson: 'Lesson'):
        assert lesson._user is not None
        text = f"{lesson._user._name} записался на занятие:\n\n" + lesson.fullInfo
        super().__init__(text)

class UserReserveWeekLessonTgEmail(TgEmail):
    def __init__(self, user: 'UserT', lesson: 'WeekLesson'):
        text = f"{user._name} записался на регулярное занятие:\n\n" + lesson.fullInfo
        super().__init__(text)


class CancelLessonTgEmail(TgEmail):
    def __init__(self, user: 'UserT', lesson: 'Lesson'):
        text = f"{user._name} отменил занятие:\n\n" + lesson.fullInfo
        super().__init__(text)

class CancelWeekLessonTgEmail(TgEmail):
    def __init__(self, user: 'UserT', lesson: 'WeekLesson'):
        text = f"{user._name} отменил регулярное занятие:\n\n" + lesson.fullInfo
        super().__init__(text)

class ErrorWhenUserReserve(TgEmail):
    def __init__(self):
        super().__init__("Не получилось записаться на занятие.\n\n Слишком много записей")