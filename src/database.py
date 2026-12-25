import sqlite3
import logging

class Database:
    DB_PATH = "data/mia.db"

    def __init__(self):
        self.db_logger = logging.getLogger("database")
        self.db_logger.info("Initializing database...")
        self.__create_schema()
        self.db_logger.info("Database initialized")

    def __execute(self, query: str, parameters: tuple = ()) -> int:
        conn = None
        try:
            conn = sqlite3.connect(self.DB_PATH)
            conn.execute("PRAGMA foreign_keys = ON")
            cursor = conn.execute(query, parameters)
            conn.commit()
            return cursor.rowcount
        except sqlite3.Error:
            self.db_logger.exception("Database write failed")
            raise
        finally:
            if conn is not None:
                conn.close()

    def __fetchone(self, query: str, parameters: tuple = ()):
        conn = None
        try:
            conn = sqlite3.connect(self.DB_PATH)
            conn.execute("PRAGMA foreign_keys = ON")
            row = conn.execute(query, parameters).fetchone()
            return row[0] if row else None
        except sqlite3.Error:
            self.db_logger.exception("Database single-row query failed")
            raise
        finally:
            if conn is not None:
                conn.close()

    def __fetchall(self, query: str, parameters: tuple = ()):
        conn = None
        try:
            conn = sqlite3.connect(self.DB_PATH)
            conn.execute("PRAGMA foreign_keys = ON")
            row = conn.execute(query, parameters).fetchall()
            return row
        except sqlite3.Error:
            self.db_logger.exception("Database multi-row query failed")
            raise
        finally:
            if conn is not None:
                conn.close()

    def __create_schema(self):
        self.db_logger.info("Creating database schema")
        conn = None
        try:
            conn = sqlite3.connect(self.DB_PATH)
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS "user" (
                    user_id TEXT PRIMARY KEY NOT NULL,
                    username TEXT NOT NULL,
                    time_created DATETIME
                );

                CREATE TABLE IF NOT EXISTS preferences (
                    user_id TEXT PRIMARY KEY NOT NULL
                        REFERENCES "user"(user_id) ON DELETE CASCADE,
                    notifier BOOLEAN NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS auth (
                    auth_id INTEGER PRIMARY KEY,
                    session TEXT,
                    user_id TEXT NOT NULL REFERENCES "user"(user_id) ON DELETE CASCADE,
                    auth_state BOOLEAN,
                    time_created DATETIME
                );

                CREATE TABLE IF NOT EXISTS course (
                    course_id TEXT PRIMARY KEY NOT NULL,
                    name TEXT NOT NULL,
                    credits INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS grade (
                    grade_id INTEGER PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES "user"(user_id) ON DELETE CASCADE,
                    course_id TEXT NOT NULL REFERENCES course(course_id) ON DELETE CASCADE,
                    grade TEXT,
                    smt INTEGER,
                    smt_id TEXT,
                    date_created DATETIME NOT NULL,
                    date_modified DATETIME
                );
                """
            )
            self.db_logger.info("Database schema created")
        except sqlite3.Error:
            self.db_logger.exception("Failed to create database schema")
            raise
        finally:
            if conn is not None:
                conn.close()

    def add_user(self, user_id: str, username: str, time):
        self.db_logger.info("Adding user")
        self.__execute(
            "INSERT INTO user (user_id, username, time_created) VALUES (?, ?, ?)",
            (user_id, username, time),
        )

    def check_user(self, user_id: str):
        self.db_logger.debug("Checking whether user exists")
        return self.__fetchone(
            "SELECT COUNT(1) FROM user WHERE user_id = ?",
            (user_id,),
        )

    def add_preferences(self, user_id: str):
        self.db_logger.info("Adding user preferences")
        self.__execute(
            "INSERT INTO preferences (user_id, notifier) VALUES (?, 1)",
            (user_id,),
        )

    def set_preferences(self, user_id: str, notifier: bool):
        self.db_logger.info("Updating user preferences")
        self.__execute(
            "UPDATE preferences SET notifier = ? WHERE user_id = ?",
            (notifier, user_id),
        )

    def add_auth(self, user_id: str, session: str, time_created):
        self.db_logger.info("Adding authentication session")
        self.__execute(
            "INSERT INTO auth (session, user_id, auth_state, time_created) VALUES (?, ?, ?, ?)",
            (session, user_id, 1, time_created),
        )

    def disable_auth(self, user_id: str):
        self.db_logger.info("Disabling authentication sessions for user")
        self.__execute(
            "UPDATE auth SET auth_state = 0 WHERE user_id = ?",
            (user_id,),
        )

    def disable_auth_state(self, user_id: str, session: str):
        self.db_logger.info("Disabling authentication session")
        self.__execute(
            "UPDATE auth SET auth_state = 0 WHERE user_id = ? AND session = ?",
            (user_id, session),
        )

    def add_course(self, course_id: str, name: str, credits: int):
        self.db_logger.info("Adding course")
        self.__execute(
            "INSERT INTO course (course_id, name, credits) VALUES (?, ?, ?)",
            (course_id, name, credits),
        )

    def check_course(self, course_id: str):
        self.db_logger.debug("Checking whether course exists")
        return self.__fetchone(
            "SELECT COUNT(1) FROM course WHERE course_id = ?",
            (course_id,)
        )

    def add_grade(self, user_id: str, course_id: str,
                  grade: str, semester: int, semester_id: str, date_created):
        self.db_logger.info("Adding course grade")
        self.__execute(
            "INSERT INTO grade (user_id, course_id, grade, smt, smt_id, date_created) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, course_id, grade, semester, semester_id, date_created),
        )

    def check_grade(self, user_id: str, course_id: str):
        self.db_logger.debug("Checking whether course grade exists")
        return self.__fetchone(
            "SELECT COUNT(1) FROM grade WHERE user_id = ? AND course_id = ?",
            (user_id, course_id),
        )

    def get_grade(self, user_id: str, course_id: str):
        self.db_logger.debug("Fetching course grade")
        return self.__fetchone(
            "SELECT grade FROM grade WHERE user_id = ? AND course_id = ?",
            (user_id, course_id),
        )

    def update_grade(self, user_id: str, course_id: str, grade: str, date_modified):
        self.db_logger.info("Updating course grade")
        self.__execute(
            "UPDATE grade SET grade = ? AND date_modified = ?"
            "WHERE user_id = ? AND course_id = ?",
            (grade, date_modified, user_id, course_id),
        )

    def get_session(self, user_id: str):
        self.db_logger.info("Fetching active authentication session")
        return self.__fetchone(
            "SELECT session FROM auth WHERE user_id = ? AND auth_state = 1",
            (user_id,)
        )

    def get_active_users(self):
        self.db_logger.info("Fetching users with notifications enabled")
        rows = list(self.__fetchall(
                "SELECT user_id FROM preferences WHERE notifier = 1",
            ())
        )
        return [row[0] for row in rows]

    def delete_user(self, user_id: str):
        self.db_logger.info("Deleting user records")
        self.__execute(
                "DELETE FROM user WHERE user_id = ?",
            (user_id,))
