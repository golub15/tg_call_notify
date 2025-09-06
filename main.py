import asyncio
import contextlib
import logging
import signal

import nats
import nats.micro

from nats.aio.msg import Msg
from pydantic import BaseModel

from app.tg_calls import PyTgService
from app.tts import generate_speech
from app.config import settings


logging.basicConfig(level=logging.INFO)

tg_call: PyTgService | None = None


class NotificationRequest(BaseModel):
    users_id: list[str]
    text: str = "Оповещение от системы безопасности"


class NotificationResponse(BaseModel):
    status: str
    detail: str | None = None


async def echo(req: Msg) -> None:
    """Echo the request data back to the client."""

    try:
        req = NotificationRequest.model_validate_json(req.data)
        await generate_speech(req.text, settings.AUDIO_FILE_PATH)

        for user_id in req.users_id:
            await tg_call.add_call(user_id, settings.AUDIO_FILE_PATH)

    except Exception as e:
        print("Error validating request:", e)
        await req.respond(
            NotificationResponse(status="error", detail="Invalid request").model_dump()
        )


async def run():
    # Define an event to signal when to quit
    global tg_call

    tg_call = PyTgService()
    quit_event = asyncio.Event()

    # Attach signal handler to the event loop
    loop = asyncio.get_event_loop()
    for sig in (signal.Signals.SIGINT, signal.Signals.SIGTERM):
        loop.add_signal_handler(sig, lambda *_: quit_event.set())

    # Create an async exit stack
    async with contextlib.AsyncExitStack() as stack:
        # Connect to NATS
        nc = await stack.enter_async_context(
            await nats.connect(
                servers=[settings.NATS_URI.unicode_string()], tls_handshake_first=True,
            )
        )

        await stack.enter_async_context(tg_call)

        # Add the service
        service = await stack.enter_async_context(
            await nats.micro.add_service(nc, name="demo_service", version="0.0.1")
        )

        group = service.add_group(name="notifications")
        # Add an endpoint to the service
        await group.add_endpoint(
            name="call",
            handler=echo,
        )
        # Wait for the quit event
        await quit_event.wait()


# async def main():
#     # uvloop.install()
#
#     await  service.start()
#
#     asyncio.create_task(service.listen_tasks())
#     await generate_speech("Пожар! Хвойная 14, секция 3, этаж 7, МОП")
#
#     await service.call_queue.put((1062994592, 'audio.mp3'))
#
#     await idle()


if __name__ == "__main__":
    # uvloop.install()
    asyncio.run(run())
