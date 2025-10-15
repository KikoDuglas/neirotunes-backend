#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🎵 NeiroTunes.com - FastAPI Backend
AI-Powered Music Analysis Platform
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional
import os
from pathlib import Path
import json
from datetime import datetime
import shutil
import uuid

# Import our custom analyzer
from services.track_analyzer import TrackAnalyzer
from services.library_organizer import LibraryOrganizer
from services.suno_integration import SunoIntegration

# Configuration
UPLOAD_DIR = Path("./uploads")
RESULTS_DIR = Path("./results")
ORGANIZED_DIR = Path("./organized")

UPLOAD_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)
ORGANIZED_DIR.mkdir(exist_ok=True)

# FastAPI App
app = FastAPI(
    title="NeiroTunes API",
    description="AI-Powered Music Analysis & Organization Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшені замінити на конкретні домени
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Pydantic Models
# ============================================================================

class AnalysisResponse(BaseModel):
    """Response model for track analysis"""
    track_id: str
    status: str
    message: str
    analysis: Optional[dict] = None

class LibraryStats(BaseModel):
    """Library statistics"""
    total_tracks: int
    burning_man_ready: int
    avg_bpm: float
    avg_score: float
    genre_distribution: dict
    bpm_distribution: dict

class OrganizeRequest(BaseModel):
    """Request to organize library"""
    track_ids: Optional[List[str]] = None
    min_score: Optional[float] = 0.0
    genres: Optional[List[str]] = None

class SunoImportRequest(BaseModel):
    """Request to import from Suno"""
    cookie: str
    limit: Optional[int] = 100

# ============================================================================
# Health Check
# ============================================================================

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "app": "NeiroTunes API",
        "version": "1.0.0",
        "status": "online",
        "docs": "/api/docs"
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

# ============================================================================
# Track Analysis Endpoints
# ============================================================================

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_track(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload and analyze a single track

    Returns:
    - track_id: Unique identifier for the track
    - analysis: Full analysis results (BPM, genre, score, etc.)
    """
    try:
        # Generate unique track ID
        track_id = str(uuid.uuid4())

        # Save uploaded file
        file_extension = Path(file.filename).suffix
        filepath = UPLOAD_DIR / f"{track_id}{file_extension}"

        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Analyze track
        analyzer = TrackAnalyzer()
        analysis = analyzer.analyze_track(str(filepath))

        # Save results
        result_path = RESULTS_DIR / f"{track_id}.json"
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        return AnalysisResponse(
            track_id=track_id,
            status="success",
            message="Track analyzed successfully",
            analysis=analysis
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@app.post("/api/analyze/batch")
async def analyze_batch(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Upload and analyze multiple tracks in batch

    Returns:
    - List of track_ids
    - Analysis status for each track
    """
    try:
        results = []

        for file in files:
            track_id = str(uuid.uuid4())
            file_extension = Path(file.filename).suffix
            filepath = UPLOAD_DIR / f"{track_id}{file_extension}"

            with open(filepath, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            # Add to background tasks
            if background_tasks:
                background_tasks.add_task(analyze_track_background, track_id, filepath)

            results.append({
                "track_id": track_id,
                "filename": file.filename,
                "status": "processing"
            })

        return {
            "status": "success",
            "message": f"Processing {len(files)} tracks",
            "tracks": results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch upload failed: {str(e)}")

def analyze_track_background(track_id: str, filepath: Path):
    """Background task for track analysis"""
    try:
        analyzer = TrackAnalyzer()
        analysis = analyzer.analyze_track(str(filepath))

        result_path = RESULTS_DIR / f"{track_id}.json"
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Background analysis failed for {track_id}: {e}")

@app.get("/api/tracks/{track_id}")
async def get_track_analysis(track_id: str):
    """
    Get analysis results for a specific track
    """
    result_path = RESULTS_DIR / f"{track_id}.json"

    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Track not found")

    with open(result_path, 'r', encoding='utf-8') as f:
        analysis = json.load(f)

    return {
        "track_id": track_id,
        "status": "complete",
        "analysis": analysis
    }

@app.delete("/api/tracks/{track_id}")
async def delete_track(track_id: str):
    """Delete a track and its analysis"""
    result_path = RESULTS_DIR / f"{track_id}.json"

    # Find and delete audio file
    for file in UPLOAD_DIR.glob(f"{track_id}.*"):
        file.unlink()

    if result_path.exists():
        result_path.unlink()

    return {"status": "deleted", "track_id": track_id}

# ============================================================================
# Library Management
# ============================================================================

@app.get("/api/library", response_model=LibraryStats)
async def get_library_stats():
    """
    Get statistics about the entire library
    """
    try:
        all_analyses = []

        for result_file in RESULTS_DIR.glob("*.json"):
            with open(result_file, 'r', encoding='utf-8') as f:
                analysis = json.load(f)
                all_analyses.append(analysis)

        if not all_analyses:
            return LibraryStats(
                total_tracks=0,
                burning_man_ready=0,
                avg_bpm=0,
                avg_score=0,
                genre_distribution={},
                bpm_distribution={}
            )

        # Calculate statistics
        total_tracks = len(all_analyses)
        bm_ready = len([a for a in all_analyses if a.get('burning_man_score', 0) >= 7.0])
        avg_bpm = sum(a.get('tempo_bpm', 0) for a in all_analyses) / total_tracks
        avg_score = sum(a.get('burning_man_score', 0) for a in all_analyses) / total_tracks

        # Genre distribution
        genre_dist = {}
        for a in all_analyses:
            genre = a.get('genre_hint', 'Unknown')
            genre_dist[genre] = genre_dist.get(genre, 0) + 1

        # BPM distribution
        bpm_dist = {
            'slow (< 100)': len([a for a in all_analyses if a.get('tempo_bpm', 0) < 100]),
            'house (100-115)': len([a for a in all_analyses if 100 <= a.get('tempo_bpm', 0) < 115]),
            'techno (115-130)': len([a for a in all_analyses if 115 <= a.get('tempo_bpm', 0) < 130]),
            'trance (130-145)': len([a for a in all_analyses if 130 <= a.get('tempo_bpm', 0) < 145]),
            'fast (145+)': len([a for a in all_analyses if a.get('tempo_bpm', 0) >= 145]),
        }

        return LibraryStats(
            total_tracks=total_tracks,
            burning_man_ready=bm_ready,
            avg_bpm=round(avg_bpm, 1),
            avg_score=round(avg_score, 2),
            genre_distribution=genre_dist,
            bpm_distribution=bpm_dist
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")

@app.get("/api/library/tracks")
async def get_all_tracks(
    min_score: Optional[float] = 0.0,
    genre: Optional[str] = None,
    sort_by: Optional[str] = "score"
):
    """
    Get all tracks with filtering and sorting options
    """
    try:
        all_tracks = []

        for result_file in RESULTS_DIR.glob("*.json"):
            with open(result_file, 'r', encoding='utf-8') as f:
                analysis = json.load(f)
                track_id = result_file.stem

                # Apply filters
                if analysis.get('burning_man_score', 0) < min_score:
                    continue

                if genre and analysis.get('genre_hint') != genre:
                    continue

                all_tracks.append({
                    "track_id": track_id,
                    **analysis
                })

        # Sort
        if sort_by == "score":
            all_tracks.sort(key=lambda x: x.get('burning_man_score', 0), reverse=True)
        elif sort_by == "bpm":
            all_tracks.sort(key=lambda x: x.get('tempo_bpm', 0))
        elif sort_by == "duration":
            all_tracks.sort(key=lambda x: x.get('duration_min', 0), reverse=True)

        return {
            "total": len(all_tracks),
            "tracks": all_tracks
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get tracks: {str(e)}")

@app.post("/api/library/organize")
async def organize_library(request: OrganizeRequest):
    """
    Organize library by genre and quality

    Creates organized folder structure:
    - Genre folders
    - Quality subfolders (Excellent, Good, Decent, etc.)
    - Professional filenames with metadata
    """
    try:
        organizer = LibraryOrganizer(RESULTS_DIR, ORGANIZED_DIR)

        result = organizer.organize(
            min_score=request.min_score,
            genres=request.genres
        )

        return {
            "status": "success",
            "message": "Library organized successfully",
            "organized_tracks": result.get('organized_count', 0),
            "output_path": str(ORGANIZED_DIR)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Organization failed: {str(e)}")

@app.get("/api/library/export")
async def export_library():
    """
    Export organized library as ZIP file
    """
    try:
        zip_path = ORGANIZED_DIR / "library.zip"

        # Create ZIP (implement this)
        # shutil.make_archive(...)

        return FileResponse(
            path=zip_path,
            filename="neirotunes_library.zip",
            media_type="application/zip"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# ============================================================================
# Suno Integration
# ============================================================================

@app.post("/api/suno/import")
async def import_from_suno(request: SunoImportRequest, background_tasks: BackgroundTasks):
    """
    Import tracks from Suno library

    Requires Suno cookie for authentication
    """
    try:
        suno = SunoIntegration(request.cookie)

        # Start background task
        background_tasks.add_task(
            suno.import_tracks,
            limit=request.limit,
            output_folder=UPLOAD_DIR
        )

        return {
            "status": "processing",
            "message": f"Importing up to {request.limit} tracks from Suno"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Suno import failed: {str(e)}")

# ============================================================================
# Run Server
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
