#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Library Organizer Service
Організація бібліотеки по жанрах і якості
"""

import json
import shutil
from pathlib import Path
from typing import List, Optional, Dict


class LibraryOrganizer:
    """Організатор музичної бібліотеки"""

    def __init__(self, results_dir: Path, output_dir: Path):
        self.results_dir = Path(results_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def organize(
        self,
        min_score: float = 0.0,
        genres: Optional[List[str]] = None
    ) -> Dict:
        """
        Організує бібліотеку по жанрах і якості

        Args:
            min_score: Мінімальний BM score для включення
            genres: Список жанрів для фільтрації

        Returns:
            Статистика організації
        """
        organized_count = 0
        errors = 0

        for result_file in self.results_dir.glob("*.json"):
            try:
                with open(result_file, 'r', encoding='utf-8') as f:
                    track = json.load(f)

                # Фільтри
                if track.get('burning_man_score', 0) < min_score:
                    continue

                if genres and track.get('genre_hint') not in genres:
                    continue

                # Визначаємо структуру папок
                genre_folder = self._map_genre_to_folder(track['genre_hint'])
                quality_folder = self._get_quality_folder(track['burning_man_score'])

                # Створюємо шлях
                target_dir = self.output_dir / genre_folder / quality_folder
                target_dir.mkdir(parents=True, exist_ok=True)

                # Копіюємо файл
                source_path = Path(track['filepath'])
                if source_path.exists():
                    new_filename = self._create_professional_filename(track)
                    target_path = target_dir / new_filename
                    shutil.copy2(source_path, target_path)
                    organized_count += 1

            except Exception as e:
                print(f"Error organizing {result_file}: {e}")
                errors += 1

        return {
            'organized_count': organized_count,
            'errors': errors,
            'output_path': str(self.output_dir)
        }

    def _map_genre_to_folder(self, genre: str) -> str:
        """Мапить жанр на назву папки"""
        genre_mapping = {
            'Ambient/Downtempo': '01_Ambient_Downtempo',
            'Trip-Hop/Experimental': '02_Trip_Hop_Experimental',
            'House/Deep House': '03_House_Deep_House',
            'Melodic Techno': '04_Melodic_Techno',
            'Techno/Progressive': '05_Techno_Progressive',
            'Trance/Psytrance': '06_Trance_Psytrance',
            'Hard Techno/Drum & Bass': '07_Hard_Techno_DnB',
        }
        return genre_mapping.get(genre, '99_Other')

    def _get_quality_folder(self, bm_score: float) -> str:
        """Визначає підпапку за якістю"""
        if bm_score >= 8.0:
            return 'A_Excellent_(8-10)'
        elif bm_score >= 7.0:
            return 'B_Good_(7-8)'
        elif bm_score >= 6.0:
            return 'C_Decent_(6-7)'
        elif bm_score >= 5.0:
            return 'D_Needs_Work_(5-6)'
        else:
            return 'E_Low_Quality_(0-5)'

    def _create_professional_filename(self, track: dict) -> str:
        """Створює професійну назву файлу"""
        filename = track['filename']
        bpm = int(track['tempo_bpm'])
        duration_min = int(track['duration_min'])
        duration_sec = int((track['duration_min'] - duration_min) * 60)
        score = track['burning_man_score']
        ext = track['file_format']

        # Формат: Filename [BPM] (Xm Ys) [Score].ext
        base_name = Path(filename).stem
        new_filename = f"{base_name} [{bpm}BPM] ({duration_min}m{duration_sec:02d}s) [BM{score:.1f}]{ext}"

        return new_filename
