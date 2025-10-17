#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Backend Tests
Basic tests for NeiroTunes API
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


# ============================================================================
# Health Check Tests
# ============================================================================

def test_root_endpoint():
    """Test root endpoint returns correct info"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["app"] == "NeiroTunes API"
    assert data["status"] == "online"


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


# ============================================================================
# Authentication Tests
# ============================================================================

def test_register_user():
    """Test user registration"""
    response = client.post(
        "/api/auth/register",
        json={
            "email": f"test_{pytest.__version__}@example.com",
            "password": "testpass123",
            "full_name": "Test User"
        }
    )
    # May fail if user exists, but should return 200 or 400
    assert response.status_code in [200, 400]


def test_login_demo_user():
    """Test login with demo credentials"""
    response = client.post(
        "/api/auth/login",
        json={
            "email": "demo@neirotunes.com",
            "password": "demo123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "demo@neirotunes.com"


def test_login_invalid_credentials():
    """Test login with invalid credentials"""
    response = client.post(
        "/api/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 401


def test_get_me_without_auth():
    """Test /api/auth/me without authentication"""
    response = client.get("/api/auth/me")
    assert response.status_code == 403  # Forbidden without token


def test_get_me_with_auth():
    """Test /api/auth/me with valid token"""
    # First login
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "demo@neirotunes.com",
            "password": "demo123"
        }
    )
    token = login_response.json()["access_token"]

    # Then access protected endpoint
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "demo@neirotunes.com"
    assert data["authenticated"] is True


# ============================================================================
# Library Tests
# ============================================================================

def test_get_library_stats():
    """Test library statistics endpoint"""
    response = client.get("/api/library")
    assert response.status_code == 200
    data = response.json()
    assert "total_tracks" in data
    assert "burning_man_ready" in data
    assert "avg_bpm" in data


def test_get_all_tracks():
    """Test get all tracks endpoint"""
    response = client.get("/api/library/tracks")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "tracks" in data


def test_get_tracks_with_filters():
    """Test tracks endpoint with filters"""
    response = client.get("/api/library/tracks?min_score=7.0&sort_by=bpm")
    assert response.status_code == 200


# ============================================================================
# Track Analysis Tests (would need actual file upload)
# ============================================================================

def test_analyze_endpoint_exists():
    """Test that analyze endpoint exists"""
    # This will fail without file, but endpoint should be accessible
    response = client.post("/api/analyze")
    assert response.status_code in [422, 400]  # Validation error expected


def test_get_nonexistent_track():
    """Test getting a track that doesn't exist"""
    response = client.get("/api/tracks/nonexistent-id")
    assert response.status_code == 404


# ============================================================================
# Export Tests
# ============================================================================

def test_export_empty_library():
    """Test exporting when library is empty"""
    response = client.get("/api/library/export")
    # Should return 404 if no tracks
    assert response.status_code in [200, 404]


# ============================================================================
# Run Tests
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
