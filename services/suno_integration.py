#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Suno Integration Service
Інтеграція з Suno API для автоматичного імпорту треків
"""

import requests
import time
from pathlib import Path
import re


class SunoIntegration:
    """Інтеграція з Suno для автоматичного завантаження треків"""

    def __init__(self, cookie: str):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Cookie': cookie,
            'Accept': 'application/json',
            'Referer': 'https://suno.com/library'
        })
        self.api_base = "https://studio-api.suno.ai"

    def get_library_songs(self, limit: int = 100):
        """
        Отримує список пісень з бібліотеки Suno

        Args:
            limit: Максимальна кількість пісень

        Returns:
            List of songs
        """
        all_songs = []
        page = 0

        while len(all_songs) < limit:
            try:
                url = f"{self.api_base}/api/feed/"
                params = {'page': page}

                response = self.session.get(url, params=params, timeout=30)

                if response.status_code == 401:
                    raise Exception("Unauthorized - invalid or expired cookie")

                if response.status_code != 200:
                    break

                data = response.json()
                songs = data.get('clips', [])

                if not songs:
                    break

                all_songs.extend(songs)
                page += 1
                time.sleep(1)  # Rate limiting

            except Exception as e:
                print(f"Error fetching page {page}: {e}")
                break

        return all_songs[:limit]

    def download_song(self, song: dict, output_folder: Path) -> bool:
        """
        Завантажує один трек з Suno

        Args:
            song: Song metadata
            output_folder: Папка для збереження

        Returns:
            True якщо успішно, False якщо помилка
        """
        try:
            song_id = song.get('id')
            title = song.get('title', 'Unknown')
            audio_url = song.get('audio_url')

            if not audio_url:
                return False

            # Створюємо назву файлу
            filename = f"{self._sanitize_filename(title)}_{song_id}.mp3"
            filepath = output_folder / filename

            # Пропускаємо якщо вже є
            if filepath.exists():
                return True

            # Завантажуємо
            response = self.session.get(audio_url, timeout=60)

            if response.status_code == 200:
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                return True

            return False

        except Exception as e:
            print(f"Error downloading {song.get('title')}: {e}")
            return False

    def import_tracks(self, limit: int, output_folder: Path):
        """
        Імпортує треки з Suno в локальну бібліотеку

        Args:
            limit: Максимальна кількість треків
            output_folder: Папка для збереження
        """
        songs = self.get_library_songs(limit)

        for i, song in enumerate(songs, 1):
            print(f"Downloading {i}/{len(songs)}: {song.get('title')}")
            self.download_song(song, output_folder)
            time.sleep(0.5)  # Rate limiting

    def _sanitize_filename(self, text: str) -> str:
        """Очищає текст для назви файлу"""
        text = re.sub(r'[<>:"/\\|?*]', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) > 150:
            text = text[:150]
        return text
