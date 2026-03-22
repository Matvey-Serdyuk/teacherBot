from abc import ABC, abstractmethod
from enum import Enum, auto

from typing import TYPE_CHECKING, Optional
if TYPE_CHECKING:
    from users.user import User


class EventType(Enum):
    UNTYPED = auto()
    TEXT_MESSAGE = auto()

class Event(ABC):
    def __init__(self, user: Optional['User'] = None):
        self._type = EventType.UNTYPED
        if user is not None:
            self.start(user)

    def start(self, user : 'User'):
        pass

    @property
    def type(self):
        return self._type

class TextMessageEvent(Event):
    def __init__(self):
        super().__init__()
        self._type = EventType.TEXT_MESSAGE
    
    @abstractmethod
    async def event(self, user: 'User', text: str) -> None:
        raise NotImplementedError("Метод event() должен быть реализован в наследнике.")