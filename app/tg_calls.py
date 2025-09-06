import asyncio
import logging
from pathlib import Path

import ntgcalls
import pytgcalls.exceptions
from pydantic import BaseModel

from telethon import TelegramClient

from pytgcalls import filters as fl, filters
from pytgcalls import PyTgCalls
from pytgcalls.types import Update
from app.config import settings

logger = logging.getLogger(__name__)


class ActiveCall(BaseModel):
    chat_id: int
    media_url: str
    stream_ended: bool = False
    times: int = 0


class PyTgService:
    def __init__(self):
        self.loop = asyncio.get_event_loop()
        self.tg_app = TelegramClient(
            settings.TG_SESSION_FILE,
            settings.TG_API_ID,
            settings.TG_API_HASH,
            loop=self.loop,
        )
        self.client = PyTgCalls(self.tg_app)
        self.current_calls: dict[int, ActiveCall] = {}
        self.client.add_handler(self.my_handler, filters.stream_end())

        self.update_task: asyncio.Task | None = None
        self.call_queue = asyncio.Queue(maxsize=20)

        self.mu = asyncio.Lock()

    # @call_py.on_update(filters.stream_end())
    async def my_handler(self, client: PyTgCalls, update: Update):
        # await asyncio.sleep(1)
        logger.info("Stream ended event received for chat %s", update.chat_id)

        if update.chat_id in self.current_calls:
            call = self.current_calls[update.chat_id]

            try:
                if call.times > 3:
                    print(f"Stream ended for chat {call.chat_id}, leaving call")

                    await self.client.leave_call(chat_id=call.chat_id)
                    del self.current_calls[call.chat_id]
                    return

                await self.client.play(call.chat_id, call.media_url)

                call.times += 1

            except Exception as e:
                logger.error(f"Error playing audio: {e}")
                del self.current_calls[call.chat_id]
                return

    async def start(self):
        await self.client.start()
        self.update_task = self.loop.create_task(self.listen_tasks())

        print("PyTgService started")

    async def listen_tasks(self):
        while True:
            await asyncio.sleep(1)
            chat_id = 0
            try:

                str_chat_id, media_url = await self.call_queue.get()
                chat_id = await self.client.resolve_chat_id(str_chat_id)

                # if chat_id in self.current_calls:
                #     logger.info(f"Call already active for chat {chat_id}, waiting...")
                #     # self.call_queue.task_done()
                #     continue

                logger.info(f"Starting call for chat {chat_id} with media {media_url}")

                await self.client.play(chat_id, media_url)

                self.current_calls[chat_id] = ActiveCall(
                    chat_id=chat_id, media_url=media_url, stream_ended=False
                )

                self.call_queue.task_done()
            except pytgcalls.exceptions.CallBusy:
                logger.error(f"Call is busy for chat {chat_id}")
                # self.call_queue.task_done()
            except ntgcalls.TelegramServerError:
                pass
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.exception(e)

    async def stop(self):
        self.update_task.cancel()
        await self.update_task

        for chat_id in list(self.current_calls.keys()):
            try:
                await self.client.leave_call(chat_id=chat_id)
            except Exception as e:
                logger.error(f"Error leaving call for chat {chat_id}: {e}")
            del self.current_calls[chat_id]

    async def add_call(self, chat_id: str, media_url: Path):

        logger.info("Adding call to queue, %s, %s", chat_id, media_url)
        await self.call_queue.put((chat_id, str(media_url)))

    async def __aenter__(self):
        await self.start()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()
