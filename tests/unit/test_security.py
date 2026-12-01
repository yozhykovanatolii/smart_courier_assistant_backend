from datetime import datetime, timedelta, timezone
import jwt
import pytest
from security import create_token, ALGORITHM, SECRET_KEY


def test_create_token_contains_payload_and_type():
    input_data = {'sub': '42'}
    token = create_token(
        token_data=input_data, expires_time_minutes=30, token_type='access',
    )
    decoded = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    assert decoded['sub'] == '42'
    assert decoded['type'] == 'access'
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