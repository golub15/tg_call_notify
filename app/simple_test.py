from telethon import TelegramClient

from app.config import settings
from pytgcalls import idle
from pytgcalls import PyTgCalls

app = TelegramClient(
    settings.TG_SESSION_FILE,
    settings.TG_API_ID,
    settings.TG_API_HASH,
)

call_py = PyTgCalls(app)
call_py.start()
call_py.play(
    settings.TG_TEST_USER_ID,
    "http://docs.evostream.com/sample_content/assets/sintel1m720p.mp4",
)
idle()
