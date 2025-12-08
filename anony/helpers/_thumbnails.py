# Copyright (c) 2025 AnonymousX1025
# Licensed under the MIT License.
# This file is part of AnonXMusic


import os
import aiohttp
from PIL import (
    Image,
    ImageDraw,
    ImageEnhance,
    ImageFilter,
    ImageFont,
    ImageOps,
)

from anony import config
from anony.helpers import Track


class Thumbnail:
    def __init__(self):
        # ye rect ab direct use nahi ho raha, but rakha hua hai
        self.rect = (914, 514)
        self.fill = (255, 255, 255)
        self.mask = Image.new("L", self.rect, 0)
        # base fonts
        self.font1 = ImageFont.truetype("anony/helpers/font.ttf", 30)
        self.font2 = ImageFont.truetype("anony/helpers/font2.ttf", 30)

    async def save_thumb(self, output_path: str, url: str) -> str:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                with open(output_path, "wb") as f:
                    f.write(await resp.read())
            return output_path

    async def generate(self, song: Track, size=(1280, 720)) -> str:
        """
        Vinyl-style NOW PLAYING thumbnail:
        - Left side: black record + center me circular song thumbnail
        - Right side: NOW PLAYING badge, title, duration, views, progress bar
        """
        try:
            os.makedirs("cache", exist_ok=True)

            temp = f"cache/temp_{song.id}.jpg"
            output = f"cache/{song.id}.png"

            # agar pehle se bana hua hai to direct wahi de de
            if os.path.exists(output):
                return output

            # thumbnail download
            await self.save_thumb(temp, song.thumbnail)
            base_thumb = Image.open(temp).convert("RGB")

            W, H = size
            # ---- Background (dark gradient style) ----
            image = Image.new("RGB", (W, H), (10, 8, 20))
            draw = ImageDraw.Draw(image)

            # halka gradient
            for i in range(0, W, 10):
                draw.rectangle([i, 0, i + 10, H], fill=(30, 10, 50))

            # optional: blurred big thumb blended in background
            try:
                bg_blur = base_thumb.resize((W, H), Image.Resampling.LANCZOS)
            except Exception:
                bg_blur = base_thumb.resize((W, H))
            bg_blur = bg_blur.filter(ImageFilter.GaussianBlur(40))
            bg_blur = ImageEnhance.Brightness(bg_blur).enhance(0.25)
            image = Image.blend(image, bg_blur, alpha=0.5)
            draw = ImageDraw.Draw(image)

            # ---- Vinyl disc on left ----
            center = (H // 2, H // 2)  # square side
            outer_r = 280
            inner_r = 110

            # outer disc
            draw.ellipse(
                [
                    center[0] - outer_r,
                    center[1] - outer_r,
                    center[0] + outer_r,
                    center[1] + outer_r,
                ],
                fill=(8, 8, 12),
            )

            # vinyl rings
            for r in range(inner_r + 10, outer_r, 16):
                draw.ellipse(
                    [
                        center[0] - r,
                        center[1] - r,
                        center[0] + r,
                        center[1] + r,
                    ],
                    outline=(25, 25, 35),
                )

            # center circular thumbnail
            thumb_size = inner_r * 2
            try:
                thumb = base_thumb.resize(
                    (thumb_size, thumb_size), Image.Resampling.LANCZOS
                )
            except Exception:
                thumb = base_thumb.resize((thumb_size, thumb_size))

            mask = Image.new("L", (thumb_size, thumb_size), 0)
            mdraw = ImageDraw.Draw(mask)
            mdraw.ellipse((0, 0, thumb_size, thumb_size), fill=255)

            image.paste(
                thumb,
                (center[0] - inner_r, center[1] - inner_r),
                mask,
            )

            # ---- Fonts (bigger for title) ----
            try:
                title_font = ImageFont.truetype(
                    "anony/helpers/font2.ttf", 54
                )
                label_font = ImageFont.truetype(
                    "anony/helpers/font.ttf", 32
                )
                small_font = ImageFont.truetype(
                    "anony/helpers/font.ttf", 24
                )
            except Exception:
                # fallback to already-loaded fonts
                title_font = self.font2
                label_font = self.font1
                small_font = self.font1

            right_x = 680  # right side start

            # ---- NOW PLAYING badge ----
            tag_text = "NOW PLAYING"
            tw, th = draw.textsize(tag_text, font=small_font)
            pad_x, pad_y = 26, 10
            tag_rect = [
                right_x,
                140,
                right_x + tw + pad_x * 2,
                140 + th + pad_y * 2,
            ]
            draw.rounded_rectangle(
                tag_rect, radius=30, fill=(150, 110, 255)
            )
            draw.text(
                (tag_rect[0] + pad_x, tag_rect[1] + pad_y),
                tag_text,
                font=small_font,
                fill=(255, 255, 255),
            )

            # ---- Title (Channel – Song) ----
            channel = (song.channel_name or "")[:25]
            title = f"{channel} – {song.title[:40]}"
            title_y = tag_rect[3] + 30
            draw.text(
                (right_x, title_y),
                title,
                font=title_font,
                fill=(255, 255, 255),
            )

            # underline
            line_y = title_y + 70
            draw.line(
                (right_x, line_y, W - 120, line_y),
                fill=(190, 140, 255),
                width=4,
            )

            # ---- Duration & Views ----
            duration_txt = song.duration or "0:00"
            views_txt = (song.view_count or "").strip() or "N/A"

            info_y = line_y + 40
            draw.text(
                (right_x, info_y),
                "Duration:",
                font=label_font,
                fill=(220, 220, 230),
            )
            draw.text(
                (right_x + 210, info_y),
                duration_txt,
                font=label_font,
                fill=(195, 150, 255),
            )

            info_y2 = info_y + 60
            draw.text(
                (right_x, info_y2),
                "Views:",
                font=label_font,
                fill=(220, 220, 230),
            )
            draw.text(
                (right_x + 210, info_y2),
                views_txt,
                font=label_font,
                fill=(195, 150, 255),
            )

            # ---- Progress bar ----
            bar_top_y = info_y2 + 110
            start_x = right_x
            end_x = W - 120

            # left time (start)
            draw.text(
                (start_x, bar_top_y - 32),
                "0:01",
                font=small_font,
                fill=(235, 235, 240),
            )
            # right time (song duration)
            draw.text(
                (end_x - 70, bar_top_y - 32),
                duration_txt,
                font=small_font,
                fill=(235, 235, 240),
            )

            bar_h = 10
            # background bar
            draw.rounded_rectangle(
                [start_x, bar_top_y, end_x, bar_top_y + bar_h],
                radius=bar_h // 2,
                fill=(60, 60, 80),
            )

            # simple fixed progress (20%)
            progress = 0.20
            px = start_x + int((end_x - start_x) * progress)

            # filled bar
            draw.rounded_rectangle(
                [start_x, bar_top_y, px, bar_top_y + bar_h],
                radius=bar_h // 2,
                fill=(210, 160, 255),
            )

            # knob
            knob_r = 11
            draw.ellipse(
                [px - knob_r, bar_top_y - 3, px + knob_r, bar_top_y + bar_h + 3],
                fill=(255, 255, 255),
            )

            # save final
            image.save(output)
            os.remove(temp)
            return output

        except Exception:
            # agar kuch bhi galat ho jaye to default thumbnail
            return config.DEFAULT_THUMB
