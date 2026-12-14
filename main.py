import asyncio
import importlib
import logging
import pkgutil

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, ErrorEvent

from app import handlers
from app.config import config
from app.services.admin import admin_log


async def main():
    logging.basicConfig(level=logging.INFO)
    bot, dp = Bot(config.bot_token), Dispatcher()
    # handlers ফোল্ডারের সব মডিউল নিজে থেকে লোড হয়। ছোট PRIORITY আগে চলে।
    modules = [importlib.import_module(f"app.handlers.{m.name}")
               for m in pkgutil.iter_modules(handlers.__path__)]
    modules.sort(key=lambda m: getattr(m, "PRIORITY", 50))
    tasks = []
    for module in modules:
        dp.include_router(module.router)
        if hasattr(module, "background"):  # ঐচ্ছিক ব্যাকগ্রাউন্ড কাজ
            tasks.append(asyncio.create_task(module.background(bot)))
    @dp.errors()
    async def on_error(event: ErrorEvent):
        logging.error("হ্যান্ডলার ত্রুটি", exc_info=event.exception)
        await admin_log(bot, f"⚠️ ত্রুটি: {type(event.exception).__name__}: {event.exception}")

    await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in (
        ("start", "মেনু"), ("buy", "প্রিমিয়াম কিনুন"), ("premium", "স্ট্যাটাস"),
        ("ask", "এআইকে প্রশ্ন"), ("joinvip", "VIP চ্যানেলে যোগ দিন"), ("rules", "নিয়ম"), ("paysupport", "পেমেন্ট সহায়তা"))])
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for task in tasks:
            task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
