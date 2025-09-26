import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw  # Добавили ImageDraw в импорт
import io
import random

BOT_TOKEN = "8198178738:AAE2fZYPJrTgLPXTMTQhDrMyBOmyBliII-w"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def add_watermark(photo_bytes: bytes, watermark_path: str) -> io.BytesIO:
    # Открываем основное изображение
    with Image.open(io.BytesIO(photo_bytes)) as base_image:
        # Конвертируем в RGBA если нужно
        if base_image.mode != 'RGBA':
            base_image = base_image.convert('RGBA')

        # Затемняем изображение на 50%
        enhancer = ImageEnhance.Brightness(base_image)
        base_image = enhancer.enhance(1.1)

        # Уменьшаем насыщенность на 30%
        saturation_enhancer = ImageEnhance.Color(base_image)
        base_image = saturation_enhancer.enhance(0.7)  # 0.7 = 70% от исходной насыщенности

        # Добавляем цифровой шум
        base_image = add_digital_noise(base_image)

        # Альтернатива: обрезка до квадрата (как в Instagram)
        size = min(base_image.width, base_image.height)
        left = (base_image.width - size) // 2
        top = (base_image.height - size) // 2
        right = left + size
        bottom = top + size
        square_image = base_image.crop((left, top, right, bottom))

        # Открываем водяной знак
        with Image.open(watermark_path) as watermark:
            # Вычисляем размеры для водяного знака (50% от ширины квадратного изображения)
            wm_size = int(size * 1.0)

            # Масштабируем водяной знак с сохранением пропорций
            wm_ratio = watermark.height / watermark.width
            new_height = int(wm_size * wm_ratio)
            resized_wm = watermark.resize((wm_size, new_height), Image.Resampling.LANCZOS)

            # Создаем прозрачный слой для водяного знака
            transparent = Image.new('RGBA', (size, size), (0, 0, 0, 0))

            # Вычисляем позицию для размещения по центру квадрата
            x = (size - wm_size) // 2
            y = (size - new_height) // 2

            # Накладываем водяной знак на прозрачный слой
            transparent.paste(resized_wm, (x, y))

            # Комбинируем квадратное изображение с водяным знаком
            result = Image.alpha_composite(square_image, transparent)

            # Сохраняем результат в bytes
            output = io.BytesIO()
            result.save(output, format='PNG')
            output.seek(0)
            return output


def add_digital_noise(image, intensity=0.5):
    """
    Добавляет цифровой шум к изображению
    intensity: интенсивность шума (0-1)
    """
    # Создаем копию изображения
    noisy_image = image.copy()
    pixels = noisy_image.load()

    # Проходим по всем пикселям изображения
    for i in range(noisy_image.width):
        for j in range(noisy_image.height):
            # С вероятностью intensity добавляем шум
            if random.random() < intensity:
                # Получаем текущий цвет пикселя
                r, g, b, a = pixels[i, j]

                # Генерируем случайное значение для шума
                noise_value = random.randint(-50, 50)

                # Добавляем шум к каждому каналу
                r = max(0, min(255, r + noise_value))
                g = max(0, min(255, g + noise_value))
                b = max(0, min(255, b + noise_value))

                # Устанавливаем новый цвет пикселя
                pixels[i, j] = (r, g, b, a)

    return noisy_image


@dp.message(Command("start"))
async def start_handler(message: Message):
    await message.answer("отправь любую фотографию")


@dp.message(lambda message: message.photo or message.document)
async def process_image(message: Message):
    try:
        if message.photo:
            file_id = message.photo[-1].file_id
        elif message.document and message.document.mime_type.startswith('image/'):
            file_id = message.document.file_id
        else:
            await message.answer("жду фотографию")
            return

        # Скачиваем файл
        file = await bot.get_file(file_id)
        file_bytes = await bot.download_file(file.file_path)

        # Проверяем наличие файла watermark.png
        if not os.path.exists("assets/snoopy3.png"):
            await message.answer("Ошибка: файл watermark.png не найден!")
            return

        # Обрабатываем изображение
        output = await add_watermark(file_bytes.read(), "assets/snoopy3.png")

        # Текст с ссылкой под фотографией
        caption = "[акустикк акустикк акустикк акустикк акустикк акустикк акустикк акустикк акустикк ](https://t.me/acoustc)"

        # Отправляем результат с подписью
        await message.answer_photo(
            types.BufferedInputFile(output.read(), filename="result.png"),
            caption=caption,
            parse_mode='Markdown'
        )

    except Exception as e:
        await message.answer(f"Произошла ошибка: {str(e)}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(dp.start_polling(bot))