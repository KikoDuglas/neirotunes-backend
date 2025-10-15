#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Track Analyzer Service
Адаптація вашого batch_analyzer.py для FastAPI
"""

import librosa
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, Any


class TrackAnalyzer:
    """AI-powered track analyzer"""

    def __init__(self):
        self.audio_formats = ['.mp3', '.wav', '.flac', '.ogg', '.m4a']

    def analyze_track(self, filepath: str) -> Dict[str, Any]:
        """
        Детальний аналіз треку

        Args:
            filepath: Шлях до аудіо файлу

        Returns:
            Dictionary з повним аналізом треку
        """
        try:
            filepath = Path(filepath)

            # Завантаження аудіо (обмежуємо до 10 хвилин)
            y, sr = librosa.load(filepath, sr=None, duration=600)
            duration = librosa.get_duration(y=y, sr=sr)

            # Темпо і біт
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)

            # Спектральний аналіз
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]

            # RMS енергія (гучність)
            rms = librosa.feature.rms(y=y)[0]

            # Zero crossing rate (перкусія)
            zcr = librosa.feature.zero_crossing_rate(y)[0]

            # Хроматичні фічі (гармонія)
            chroma = librosa.feature.chroma_stft(y=y, sr=sr)

            # MFCC (тембр)
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)

            # Динамічний діапазон
            dynamic_range = np.max(rms) - np.min(rms)

            # Аналіз структури
            segments = librosa.effects.split(y, top_db=20)

            # Оцінка "енергії" треку
            energy_score = np.mean(rms) * 100

            # Визначення жанру
            genre_hint = self._guess_genre(
                float(tempo[0]) if hasattr(tempo, '__len__') else float(tempo),
                energy_score,
                np.mean(zcr)
            )

            # Burning Man readiness score
            bm_score = self._calculate_bm_score(
                duration,
                float(tempo[0]) if hasattr(tempo, '__len__') else float(tempo),
                energy_score,
                dynamic_range,
                filepath.suffix.lower()
            )

            result = {
                'filename': filepath.name,
                'filepath': str(filepath),
                'file_format': filepath.suffix.lower(),
                'file_size_mb': round(filepath.stat().st_size / (1024 * 1024), 2),

                # Базові параметри
                'duration_sec': float(duration),
                'duration_min': float(duration / 60),
                'tempo_bpm': float(tempo[0]) if hasattr(tempo, '__len__') else float(tempo),
                'num_beats': int(len(beats)),
                'sample_rate': int(sr),

                # Частотний аналіз
                'avg_spectral_centroid': float(np.mean(spectral_centroids)),
                'spectral_centroid_std': float(np.std(spectral_centroids)),
                'avg_spectral_rolloff': float(np.mean(spectral_rolloff)),
                'avg_spectral_bandwidth': float(np.mean(spectral_bandwidth)),

                # Енергія і динаміка
                'avg_rms_energy': float(np.mean(rms)),
                'max_rms_energy': float(np.max(rms)),
                'min_rms_energy': float(np.min(rms)),
                'dynamic_range': float(dynamic_range),
                'energy_score': float(energy_score),

                # Перкусія
                'avg_zero_crossing': float(np.mean(zcr)),
                'zcr_std': float(np.std(zcr)),

                # Структура
                'num_segments': int(len(segments)),

                # Гармонія
                'chroma_mean': chroma.mean(axis=1).tolist(),

                # Тембр (перші 5 MFCC коефіцієнтів)
                'mfcc_means': mfccs.mean(axis=1).tolist()[:5],

                # AI оцінки
                'genre_hint': genre_hint,
                'burning_man_score': round(bm_score, 2),
                'burning_man_ready': bm_score >= 7.0,

                # Рекомендації
                'recommendations': self._get_recommendations(bm_score, duration, filepath.suffix),

                # Метадані
                'analyzed_at': datetime.now().isoformat(),
            }

            return result

        except Exception as e:
            return {
                'filename': Path(filepath).name,
                'error': str(e),
                'analyzed_at': datetime.now().isoformat(),
            }

    def _guess_genre(self, bpm: float, energy: float, zcr: float) -> str:
        """Базове визначення жанру за BPM, енергією та перкусією"""
        if bpm < 100:
            if energy < 10:
                return "Ambient/Downtempo"
            else:
                return "Trip-Hop/Experimental"
        elif 100 <= bpm < 115:
            return "House/Deep House"
        elif 115 <= bpm < 130:
            if zcr > 0.05:
                return "Techno/Progressive"
            else:
                return "Melodic Techno"
        elif 130 <= bpm < 145:
            return "Trance/Psytrance"
        else:
            return "Hard Techno/Drum & Bass"

    def _calculate_bm_score(
        self,
        duration: float,
        bpm: float,
        energy: float,
        dynamic_range: float,
        file_format: str
    ) -> float:
        """
        Розраховує Burning Man Readiness Score (0-10)

        Критерії:
        - Тривалість (важливо для DJ sets)
        - BPM (ідеально 110-135 для Burning Man)
        - Динамічний діапазон (journey)
        - Якість файлу (WAV/FLAC кращі за MP3)
        """
        score = 5.0  # базовий score

        # Тривалість
        if duration >= 300:  # 5+ хвилин
            score += 2.0
        elif duration >= 240:  # 4+ хвилини
            score += 1.0
        elif duration < 180:  # менше 3 хвилин
            score -= 2.0

        # BPM (ідеально 110-135 для Burning Man)
        if 110 <= bpm <= 135:
            score += 1.5
        elif 95 <= bpm <= 110 or 135 <= bpm <= 145:
            score += 0.5

        # Динамічний діапазон
        if dynamic_range > 0.3:
            score += 1.0
        elif dynamic_range > 0.2:
            score += 0.5

        # Енергія
        if 10 <= energy <= 25:
            score += 0.5

        # Якість файлу
        if file_format in ['.wav', '.flac']:
            score += 1.0
        elif file_format == '.mp3':
            score -= 0.5

        return min(10.0, max(0.0, score))

    def _get_recommendations(self, score: float, duration: float, file_format: str) -> list:
        """Генерує рекомендації по покращенню треку"""
        recommendations = []

        if score < 6.0:
            recommendations.append("❌ Low score - significant improvements needed")

        if duration < 180:
            recommendations.append("⏱️ Track too short - extend to 4-5 minutes minimum")
        elif duration < 240:
            recommendations.append("⏱️ Consider extending to 5+ minutes for better DJ flow")

        if file_format == '.mp3':
            recommendations.append("🎧 Export to WAV/FLAC for better quality")

        if score >= 8.0:
            recommendations.append("✅ Excellent! Burning Man ready!")
        elif score >= 7.0:
            recommendations.append("✅ Good quality - ready with minor tweaks")

        return recommendations
