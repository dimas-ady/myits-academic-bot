import os
import sys
import logging
import shutil
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler

from bot import Bot
from database import Database

def main():
    args = sys.argv
    if(args[1] == "--reset"):
        reset()
    make_data()

    logging.basicConfig(
        level=logging.INFO,
        filename="data/mia.log",
        format="%(asctime)s - %(levelname)s [%(name)s] %(message)s",
        filemode="a",
    )
    main_logger = logging.getLogger("main")
    load_dotenv()

    token = str(os.getenv("TG_BOT_TOKEN"))
    database = Database()
    scheduler = BackgroundScheduler()
    bot = Bot(token, database)

    scheduler.add_job(
        bot.scheduled_fetch,
        trigger="interval",
        minutes=5,
        id="scheduled_fetch",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    try:
        main_logger.info("Starting bot...")
        bot.run()
    finally:
        scheduler.shutdown()
        main_logger.info("Scheduler stopped")

def reset():
    try:
        shutil.rmtree("data")
    except OSError as error:
        print(error)

def make_data():
    try:
        os.mkdir("data")
    except OSError as error:
        print(error)

if __name__ == "__main__":
    main()
