from datetime import datetime
from turtle import st

import telebot
import logging
from telebot.types import BotCommand, Message
from textwrap import dedent

from database import Database
from userdata import UserData
from request_handler import fetch_response, session_test

class Bot:
    API_TOKEN: str
    bot: telebot.TeleBot
    database: Database

    def __init__(self, token, database):
        self.bot_logger = logging.getLogger("bot")
        self.bot_logger.info("Initializing bot...")
        self.API_TOKEN = token
        self.bot = telebot.TeleBot(self.API_TOKEN)
        self.database = database
        self.set_commands()
        self.register_handlers()
        self.bot_logger.info("Bot Initialized")

    def run(self):
        self.bot_logger.info("Starting bot")
        self.bot.infinity_polling()

    def set_commands(self):
        self.bot.set_my_commands([
            BotCommand("start", "Start this bot"),
            BotCommand("help", "Show the guides"),
            BotCommand("register", "Register your account"),
            BotCommand("auth", "Set your session key"),
            BotCommand("fetch", "Fetch your courses"),
            BotCommand("notify", "Notification toggle"),
        ])

    def register_handlers(self):
        @self.bot.message_handler(commands=['start'])
        def send_start(message):
            self.bot.reply_to(message, dedent("""\
                Hi! This is unofficial MyITS Academics bot.
                This bot has some features, like GPA/GPS notifier.
                Give it a try!
                To get some informations, send me /help command.
                """))

        @self.bot.message_handler(commands=['help'])
        def send_tutorial(message):
            # TODO: Send tutorial information link
            pass

        @self.bot.message_handler(commands=['register'])
        def register_user(message: Message):
            # TODO: Do register user and send successfull information
            user_id = str(message.chat.id)
            username = str(message.from_user.username)
            self.database.add_user(user_id, username, datetime.now())
            self.database.add_preferences(user_id)
            self.bot.reply_to(message, "User registered successfully")

        @self.bot.message_handler(commands=['auth'])
        def add_auth(message: Message):
            user_id = str(message.chat.id)
            msg_list = (message.text or "").split(maxsplit=1)
            if len(msg_list) != 2:
                self.bot.reply_to(message, dedent("""\
                    Wrong Format!
                    Correct Format: /auth <session>
                    """))
                return
            session_key = msg_list[1]
            print(session_test(session_key))
            if not session_test(session_key):
                self.bot.reply_to(message, dedent("""\
                    Invalid session key!
                    Take the new key again.
                    """))
                return
            self.database.add_auth(user_id, session_key, datetime.now())
            self.bot.reply_to(message, "Authentication key has been added!")

        @self.bot.message_handler(commands=['update'])
        def update_data(message: Message):
            user_id = str(message.chat.id)
            session = str(self.database.get_session(user_id))
            json_data = fetch_response(session)

            if json_data == 0 or not json_data:
                self.bot.reply_to(message, "Data fetch failed! Try update your session key")
                return

            user_data: UserData = UserData(json_data.decode())
            self.__sync_courses(user_data.get_subjects())
            changed_courses_grade = self.__get_changed_courses_grade(
                user_id, user_data)
            if bool(changed_courses_grade):
                self.__send_updated_courses(user_id, changed_courses_grade)
                self.__update_courses_grade(user_id, changed_courses_grade)

            self.bot.reply_to(message, "Data updated successfully!")

        @self.bot.message_handler(commands=['fetch'])
        def fetch_courses(message: Message):
            user_id = str(message.chat.id)
            msg_list = (message.text or "").split(maxsplit=1)
            if len(msg_list) != 2:
                self.bot.reply_to(message, dedent("""\
                    Wrong Format!
                    Correct Format: /fetch <semester_number / all>
                    Example 1: /fetch 2
                    Example 2: /fetch all
                    """))
                return
            session = str(self.database.get_session(user_id))
            json_data = fetch_response(session)

            if json_data == 0 or not json_data:
                self.bot.reply_to(message, "Data fetch failed! Try update your session key")
                return

            user_data: UserData = UserData(json_data.decode())
            self.__sync_courses(user_data.get_subjects())

            courses: dict[str, dict] = {}
            if msg_list[1] == "all":
                courses = user_data.get_subjects()
            elif int(msg_list[1]) > 0 and int(msg_list[1]) < 15:
                courses = user_data.get_subjects_smt(msg_list[1])
            courses_txt = "Your current courses:\n"
            for course_id, course in courses.items():
                courses_txt += "-------------------\n"
                courses_txt += self.__get_course_txt(
                    course_id,
                    course["name"],
                    course["semester"],
                    course["grade"]
                )
            self.bot.send_message(user_id, courses_txt)

        @self.bot.message_handler(commands=['revoke'])
        def revoke_auth(message):
            user_id = str(message.chat.id)
            if self.database.disable_auth(user_id):
                self.bot.reply_to(message, "Session key has been revoked!")
            else:
                self.bot.reply_to(message, "You have no active session key!")

        @self.bot.message_handler(commands=['delete'])
        def delete_user(message: Message):
            user_id = str(message.chat.id)
            if self.database.check_user(user_id):
                self.bot.reply_to(message, "You aren't registered!")
                return
            self.database.delete_user(user_id)

        @self.bot.message_handler(commands=['notify'])
        def toggle_notify(message: Message):
            user_id = str(message.chat.id)
            msg_list = (message.text or "").split(maxsplit=1)
            if len(msg_list) != 2 or (str(msg_list[1])
                != "on" or str(msg_list[1]) != "off") :
                    self.bot.reply_to(message, dedent("""\
                        Wrong Format!
                        Correct Format: /notify <on/off>
                        """))
                    return
            match str.lower(msg_list[1]):
                case "on":
                    self.database.set_preferences(user_id, True)
                case "off":
                    self.database.set_preferences(user_id, False)
            self.bot.reply_to(message, "Notification setting has been changed!")

    def scheduled_fetch(self):
        scheduled_fetch_logger = logging.getLogger("scheduled_fetch")
        scheduled_fetch_logger.info("Automatic fetch has been triggered")
        active_users: list = self.database.get_active_users()
        for user_id in active_users:
            scheduled_fetch_logger.info(f"Fetching {user_id} data...")
            session = str(self.database.get_session(user_id))
            json_data = fetch_response(session)
            if json_data == 0 or not json_data:
                scheduled_fetch_logger.info(f"{user_id}'s session doesn't work.")
                self.bot.send_message(user_id, dedent("""\
                    Data fetch failed!
                    It seems that your session key expired.
                    Please change the session key.
                    """))
                self.database.disable_auth_state(user_id, session)
                continue


            user_data: UserData = UserData(json_data.decode())
            self.__sync_courses(user_data.get_subjects())
            changed_courses_grade = self.__get_changed_courses_grade(
                user_id, user_data)
            if bool(changed_courses_grade):
                self.__send_updated_courses(user_id, changed_courses_grade)
                self.__update_courses_grade(user_id, changed_courses_grade)
            scheduled_fetch_logger.info(f"{user_id}'s data has been fetched.")

    def __send_updated_courses(self, user_id: str, updated_courses: dict[str, dict]):
        updated_txt = "New Grade Detected!"
        for course_id, subject in updated_courses.items():
            updated_txt += "-------------------\n"
            updated_txt += self.__get_course_txt(
                course_id,
                subject["name"],
                subject["semester"],
                subject["grade"]
            )
            updated_txt += f"\n"
        self.bot.send_message(user_id, updated_txt)

    def __update_courses_grade(self, user_id:str, changed_courses: dict[str, dict]):
        for course_id, course in changed_courses.items():
            if self.database.check_grade(user_id, course_id) == 0:
                self.database.add_grade(
                    user_id,
                    course_id,
                    course["grade"],
                    course["semester"],
                    course["smt_id"],
                    datetime.now()
                )
                return
            if self.database.get_grade(user_id, course_id) != course["grade"]:
                self.database.update_grade(
                    user_id,
                    course_id,
                    course["grade"],
                    datetime.now()
                )

    def __sync_courses(self, courses: dict[str, dict]):
        for course_id, course in courses.items():
            if self.database.check_course(course_id) == 0:
                self.database.add_course(
                    course_id,
                    course["name"],
                    course["credit"],
                )

    def __get_changed_courses_grade(self, user_id: str, user_data: UserData):
        courses = user_data.get_subjects()
        updated_courses: dict[str, dict] = {}
        for course_id, course in courses.items():
            if (self.database.check_grade(user_id, course_id) == 0
                or self.database.get_grade(user_id, course_id) != course["grade"]):
                    updated_courses[course_id] = course
        return updated_courses


    def __get_course_txt(self, course_id: str, course_name: str, semester: str, grade: str):
        return dedent(f"""\
            Course Name: {course_name}
            Course ID: {course_id}
            Semester: {semester}
            Grade: {grade}
            """)
