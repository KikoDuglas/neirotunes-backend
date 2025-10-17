#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Authentication Service
JWT-based authentication for NeiroTunes API
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Security scheme
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token

    Args:
        data: Dictionary to encode in token (usually {"sub": user_email})
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """
    Decode and verify a JWT token

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Dependency to get current authenticated user from JWT token

    Use this as a dependency in protected endpoints:
    @app.get("/protected")
    async def protected_route(user: dict = Depends(get_current_user)):
        return {"user": user}
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    user_email: str = payload.get("sub")
    if user_email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {"email": user_email, "payload": payload}


# Simple in-memory user store (replace with database in production)
# Password hash for "demo123" pre-computed to avoid bcrypt issues during module import
USERS_DB = {
    "demo@neirotunes.com": {
        "email": "demo@neirotunes.com",
        "hashed_password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5ooKj.daE4Bze",  # "demo123"
        "full_name": "Demo User",
        "tier": "free"
    }
}


def authenticate_user(email: str, password: str) -> Optional[dict]:
    """
    Authenticate a user by email and password

    Args:
        email: User email
        password: Plain text password

    Returns:
        User dict if authentication successful, None otherwise
    """
    user = USERS_DB.get(email)
    if not user:
        return None

    if not verify_password(password, user["hashed_password"]):
        return None

    return user


def create_user(email: str, password: str, full_name: str, tier: str = "free") -> dict:
    """
    Create a new user (in-memory, replace with DB in production)

    Args:
        email: User email
        password: Plain text password
        full_name: User's full name
        tier: Subscription tier (free, pro, studio)

    Returns:
        Created user dict
    """
    if email in USERS_DB:
        raise ValueError("User already exists")

    user = {
        "email": email,
        "hashed_password": get_password_hash(password),
        "full_name": full_name,
        "tier": tier
    }

    USERS_DB[email] = user
    return user
