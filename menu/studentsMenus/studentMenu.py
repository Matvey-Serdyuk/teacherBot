from menu.menuHandler import (Menu, Button, AcceptMenu, backToMenuFunc,
        getBackButtonToPrevMenu, getBackButtonToMenu)
from menu.lessons.choiceLessonsMenu import (ChoiceReservedLessonsMenu,
    CalendarMenu, LessonListMenu, WeekMenu)
from menu.lessons.LessonsList import ShowInfoLessonCallable
from users.userType import UserType
from menu.profileMenu import EditInfoCallable, EditNameCallable

from typing import TYPE_CHECKING, cast, override, List, Optional, Callable

if TYPE_CHECKING:
    from users.AbstractUser import UserT
    from users.teacher.teacher import (Teacher, User, AbstractLesson,
                                       AbstractLessonT)

class StudentMenu(Menu):
    async def reserve(self, user: 'User'):
        await user.openMenu(
            ChoiceReservedLessonsMenuToStud(self._teacher, self._student))

    async def backToStudents(self, user: 'User'):
        assert self.prevMenu is not None and self.prevMenu.prevMenu is not None
        await user.openMenu(self.prevMenu.prevMenu, False)

    async def studentsLessons(self, user: 'User'):
        await user.openMenu(StudentLessonInfo(cast('Teacher', user), self._student))

    async def studentProfile(self, user: 'User'):
        await user.openMenu(StudentProfile(self._student))

    def __init__(self, teacher: 'Teacher', student: 'UserT'):
        self.prevMenu = None
        self._teacher = teacher
        self._student = student
        buttons : List[List['Button']] = []
        buttons.append([Button("Записать ученика", "receiveLessons", self.reserve),
                        Button("Записи ученика", "UserLessons",
                                self.studentsLessons)])
        if student._type == UserType.ABSTRACT_USER:
            buttons.append([Button("Профиль", 'Profile', self.studentProfile)])
        buttons.append([Button("⬅️ Назад", "back", self.backToStudents)])
        super().__init__(buttons, student._name)


class LessonListMenuForStud(LessonListMenu):
    def __init__(self, teacher: 'Teacher', student: 'UserT',
                  lessons: List['AbstractLessonT']=[], 
                 callableForBut: Optional[Callable]=None,
                   title: str = "Список занятий"):
        self._student = student
        super().__init__(lessons, callableForBut, title)
        self._teacher = teacher

    @override
    def updateByLessons(self, lessons: List['AbstractLessonT'], *args, **kwargs):
        if len(args) == 0 and len(kwargs) == 0:
            return super().updateByLessons(lessons, self._student)
        return super().updateByLessons(lessons, *args, *kwargs)


class ChoiceReservedLessonsMenuToStud(ChoiceReservedLessonsMenu):
    async def openDayLessons(self, user: 'User'):
        await user.openMenu(ChoiceLessonsMenuForStud(self._teacher, self._student))

    async def openWeekLessons(self, user: 'User'):
        await user.openMenu(ChoiceWeekLessonsMenuForStud(self._teacher,
                                                          self._student))
    
    def __init__(self, teacher: 'Teacher', student: 'UserT'):
        super().__init__(teacher)
        self._student = student


class ChoiceLessonsMenuForStud(CalendarMenu):
    async def dayButFunc(self, user: 'User', year: int, month: int, day: int) -> None:
        assert user._menu is not None
        menu: 'ChoiceLessonsMenuForStud' = cast(
            'ChoiceLessonsMenuForStud',user._menu
            )
        teacher: 'Teacher' = menu._teacher
        await user.openMenu(
            LessonListMenuOnDayForStud(teacher, self._student, year, month, day)
            )
    
    def __init__(self, teacher: 'Teacher', student: 'UserT'):
        self._teacher = teacher
        self._student = student
        super().__init__(dayButFunc=self.dayButFunc, checkDayFunc=self.checkDayFunc)
    
    def checkDayFunc(self, year: int, month: int, day: int) -> bool:
        for lesson in self._teacher.lessons:
            if lesson.isThisDay(year, month, day):
                return True
        return False
    
class AcceptLessonMenuForStud(AcceptMenu):
    class ConfirmLesson:
        def __init__(self, lesson: 'AbstractLesson',
                      menu: 'Menu', student: 'UserT'):
            self._lesson = lesson
            self.menu = menu
            self._student = student

        async def __call__(self, user: 'User'):
            await self._student.tryReserveLesson(self._lesson)
            await backToMenuFunc(user, self.menu.prevMenu)
    
    def __init__(self, lesson: 'AbstractLesson', student: 'UserT'):
        title = "Подтвержедение записи на занятие\n\n"

        title += lesson.fullInfo
        super().__init__(title, self.ConfirmLesson(lesson, self, student))

class LessonListMenuOnDayForStud(LessonListMenuForStud):
    class CallableForBut:
        def __init__(self, lesson: 'AbstractLesson', student: 'UserT'):
            self.lesson = lesson
            self._student = student

        async def __call__(self, user: 'User'):
            await user.openMenu(AcceptLessonMenuForStud(self.lesson, self._student))

    def __init__(self, teacher: 'Teacher', student: 'UserT',
                  year: int, month: int, day: int):
        super().__init__(teacher, student, callableForBut=self.CallableForBut)
        self._year = year
        self._month = month
        self._day = day

        self.update()

    @override
    def update(self):
        self.updateByLessons(
            self._teacher.getDayLessonsByDate(self._year, self._month, self._day),
            self._student
            )
        

class ChoiceWeekLessonsMenuForStud(WeekMenu):
    async def dayButFunc(self, user: 'User', weekday: int):
        await user.openMenu(LessonListMenuOnWeekdayForStud(self._teacher,
                                                            weekday, self._student))

    def __init__(self, teacher: 'Teacher', student: 'UserT'):
        self._teacher = teacher
        self._student = student
        super().__init__(dayFunc=self.dayButFunc, checkDayFunc=self.checkDayFunc)
    
    def checkDayFunc(self, weekday: int) -> bool:
        for weekLesson in self._teacher._weekLessons:
            if weekLesson._weekday == weekday:
                return True
        return False

class LessonListMenuOnWeekdayForStud(LessonListMenuForStud):
    class CallableForBut:
        def __init__(self, lesson: 'AbstractLesson', student: 'UserT'):
            self.lesson = lesson
            self._student = student

        async def __call__(self, user: 'User'):
            await user.openMenu(AcceptLessonMenuForStud(self.lesson, self._student))

    def __init__(self, teacher: "Teacher", weekday: int, student: 'UserT'):
        super().__init__(teacher, student, callableForBut=self.CallableForBut)
        self._weekday = weekday
    
    @override
    def update(self):
        self.updateByLessons(self._teacher.getWeekLessonsByWeekday(self._weekday),
                             self._student)
        
class StudentLessonInfo(LessonListMenu):
    def __init__(self, teacher: 'Teacher', student: 'UserT'):
        super().__init__(teacher.getStudentLessons(student), 
                         callableForBut=ShowInfoLessonCallable)
        self._teacher = teacher
        self._student = student

    @override
    def update(self):
        self.updateByLessons(self._teacher.getStudentLessons(self._student))

class StudentProfile(Menu):
    def __init__(self, student: 'UserT'):
        self.prevMenu = None
        buttons = []
        buttons.append([Button("Редактировать информацию", "editInfo",
                                EditInfoCallable(student))])
        buttons.append([Button("Редактировать имя", "editName",
                                EditNameCallable(student))])

        buttons.append([getBackButtonToPrevMenu(self)])

        super().__init__(buttons, f"👤 профиль ученика:\n\n{student.profileInfo}")
