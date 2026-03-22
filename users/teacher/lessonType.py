from enum import Enum


class LessonType(Enum):
    UNKOWN = "UNKOWN"
    DAY = "DAY"
    WEEK_GENERATED = "WEEK_GENERATED"
    WEEK = "WEEK"

    @property
    def isOnDay(self):
        return self.value == "DAY" or self.value == "WEEK_GENERATED"
    
