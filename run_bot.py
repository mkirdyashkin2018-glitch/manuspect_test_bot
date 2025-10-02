#!/usr/bin/env python3
"""
Простой скрипт для запуска Telegram бота
"""
import asyncio
import sys
from pathlib import Path

# Добавляем путь к модулю бота
sys.path.insert(0, str(Path(__file__).parent))

from bot.app.main import main

if __name__ == "__main__":
    print("🤖 Запуск Telegram бота...")
    print("Нажмите Ctrl+C для остановки")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        sys.exit(1)

