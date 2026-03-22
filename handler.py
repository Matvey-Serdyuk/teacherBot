from telegram import Update
from telegram.ext import ContextTypes
from users.userManager import UserManager
from menu.mainMenu import createMainMenu
from telegram import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from events.profileEvents import createEditInfoMenu

from typing import TYPE_CHECKING, Optional
if TYPE_CHECKING:
    from users.user import User


async def userMessage(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:    
    if not update.message:
        return
    if update.effective_user is None or update.message.text is None:
        return
    user = UserManager.getUser(update.effective_user.id)
    if user is not None:
        await user.handleText(update.message.text)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None:
        return
    user : Optional['User'] = UserManager.getUser(update.effective_user.id)
    if user is None:
        return
    if user.isRegistered:
        await user.openMenu(createMainMenu(user))
        return
    
    button = KeyboardButton(
        text="Отправить номер телефона",
        request_contact=True
    )

    keyboard = ReplyKeyboardMarkup([[button]], resize_keyboard=True)
    
    assert update.message is not None
    await update.message.reply_text(
        "Для того чтобы записываться на занятия понадобиться ваш номер телефона",
        reply_markup=keyboard
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user is None:
        return
    user = UserManager.getUser(update.effective_user.id)
    if user is None:
        return
    await user.sendHelp()
    

async def button_press(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    assert query is not None and update.effective_user is not None
    await query.answer()
    user = UserManager.getUser(update.effective_user.id)
    callbackData = query.data
    if callbackData is not None and user is not None:
        await user.pressButton(callbackData)

async def handleContact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    assert update.message is not None
    contact = update.message.contact
    assert contact is not None and contact.user_id is not None
    user : Optional['User'] = UserManager.getUser(contact.user_id)
    if user is None:
        return
    user._phone = contact.phone_number
    user._name = contact.first_name
    

    await update.message.reply_text(
        f"Спасибо! Сохранили ваш телефон",
        reply_markup=ReplyKeyboardRemove()
    )
    await user.openMenu(createEditInfoMenu(user, True))

async def updateUserData(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    pass