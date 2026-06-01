import os
from dotenv import load_dotenv

load_dotenv(override=True)

MAIL_USERNAME = "lalionare@gmail.com"
MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")

print("MAIL USERNAME:", MAIL_USERNAME)
print("MAIL PASSWORD:", repr(MAIL_PASSWORD))
