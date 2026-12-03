import jwt
import pytest
from datetime import datetime, timedelta, timezone
from exceptions.authentication_exception import (
    AccessTokenExpiredException,
    InvalidAccessTokenException,
    InvalidRefreshTokenException,
    RefreshTokenExpiredException,
)
from security import (
    ALGORITHM,
    SECRET_KEY,
    create_token,
    decode_access_token,
    decode_refresh_token,
)

def test_create_token_contains_payload_and_type():
    input_data = {"sub": "42"}
    token = create_token(
        token_data=input_data,
        expires_time_minutes=30,
        token_type="access",
    )
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded["sub"] == "42"
    assert decoded["type"] == "access"
    assert input_data == {"sub": "42"}

def test_create_token_sets_correct_expiration():
    minutes = 30
    now = datetime.now(timezone.utc)
    token = create_token(
        token_data={"sub": "1"},
        expires_time_minutes=minutes,
        token_type="access",
    )
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    expected_exp = now + timedelta(minutes=minutes)
    assert abs(decoded["exp"] - expected_exp.timestamp()) < 5

def test_decode_refresh_token_valid_returns_payload():
    token = create_token(
        token_data={"sub": "1"}, expires_time_minutes=30, token_type="refresh"
    )
    payload = decode_refresh_token(token)
    assert payload["sub"] == "1"
    assert payload["type"] == "refresh"

def test_decode_refresh_token_expired_raises_exception():
    expired_token = create_token(
        token_data={"sub": "1"}, expires_time_minutes=-1, token_type="refresh"
    )
    with pytest.raises(RefreshTokenExpiredException):
        decode_refresh_token(expired_token)

def test_decode_refresh_token_invalid_raises_exception():
    with pytest.raises(InvalidRefreshTokenException):
        decode_refresh_token("not.a.valid.jwt.token")

def test_decode_access_token_valid_returns_payload():
    token = create_token(
        token_data={"sub": "1"}, expires_time_minutes=30, token_type="access"
    )
    payload = decode_access_token(token)
    assert payload["sub"] == "1"
    assert payload["type"] == "access"

def test_decode_access_token_expired_raises_exception():
    expired_token = create_token(
        token_data={"sub": "1"}, expires_time_minutes=-1, token_type="access"
    )
    with pytest.raises(AccessTokenExpiredException):
        decode_access_token(expired_token)

def test_decode_access_token_invalid_raises_exception():
    with pytest.raises(InvalidAccessTokenException):
        decode_access_token("invalid.access.token")