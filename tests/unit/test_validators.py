import pytest
from schemas.validators import (
    validate_full_name,
    validate_order_address,
    validate_password,
)


@pytest.mark.parametrize(
    "valid_password",
    [
        "StrongPass#1",
        "Abcdefg@",
        "PASSWORD123!",
    ],
)
def test_validate_password_success(valid_password):
    assert validate_password(valid_password) == valid_password


@pytest.mark.parametrize(
    "weak_password",
    [
        "Short#1", 
        "lowercase#123",
        "NoSpecial123", 
        "",
    ],
)
def test_validate_password_weak_raises_error(weak_password):
    with pytest.raises(ValueError, match="Password is too weak"):
        validate_password(weak_password)


@pytest.mark.parametrize(
    "raw_name, expected_name",
    [
        ("Іван Коваленко", "Іван Коваленко"),
        ("  Євгеній Їжак Ґудзь  ", "Євгеній Їжак Ґудзь"),
        ("John Doe", "John Doe"),
        ("Олена", "Олена"),
    ],
)
def test_validate_full_name_success(raw_name, expected_name):
    assert validate_full_name(raw_name) == expected_name


@pytest.mark.parametrize(
    "invalid_name, error_msg",
    [
        ("   ", "Full name cannot be empty"),
        ("", "Full name cannot be empty"),
        ("Ivan123", "Full name can contain only letters and spaces"),
        ("Ivan_Ivanov", "Full name can contain only letters and spaces"),
        ("Ivan  Ivanov", "Full name can contain only letters and spaces"), 
    ],
)
def test_validate_full_name_invalid_raises_error(invalid_name, error_msg):
    with pytest.raises(ValueError, match=error_msg):
        validate_full_name(invalid_name)


@pytest.mark.parametrize(
    "valid_address",
    [
        "Запоріжжя, проспект Соборний 150",
        "Київ, вул. Хрещатик 22А",
        "Дніпро, бульвар Зоряний 1б",
        "Кам'янське, вулиця Перемоги 10",
    ],
)
def test_validate_order_address_success(valid_address):
    assert validate_order_address(valid_address) == valid_address


@pytest.mark.parametrize(
    "invalid_address, error_msg",
    [
        ("", "Address cannot be empty"),
        ("запоріжжя, Соборний 150", "Invalid format of the address"), 
        ("Запоріжжя Соборний 150", "Invalid format of the address"),   
        ("Запоріжжя, проспект Соборний", "Invalid format of the address"), 
    ],
)
def test_validate_order_address_invalid_raises_error(invalid_address, error_msg):
    with pytest.raises(ValueError, match=error_msg):
        validate_order_address(invalid_address)