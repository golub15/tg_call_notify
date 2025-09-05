from pathlib import Path
from aiogtts import aiogTTS


async def generate_speech(text: str, tts_path: Path):
    aiogtts = aiogTTS()
    await aiogtts.save(text, str(tts_path), lang="ru")
