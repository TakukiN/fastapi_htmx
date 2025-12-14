"""
Password Hashing Utilities.

パスワードのハッシュ化と検証機能を提供する。
"""

from passlib.context import CryptContext

from app.config import settings

# Create password context with bcrypt
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.BCRYPT_ROUNDS,
)


def hash_password(password: str) -> str:
    """
    Hash a plain text password.

    Args:
        password: Plain text password.

    Returns:
        Hashed password string.

    Example:
        ```python
        hashed = hash_password("mysecretpassword")
        ```
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.

    Args:
        plain_password: Plain text password to verify.
        hashed_password: Hashed password to compare against.

    Returns:
        True if password matches, False otherwise.

    Example:
        ```python
        is_valid = verify_password("mysecretpassword", hashed)
        ```
    """
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Validate password strength.

    Checks for:
    - Minimum length (8 characters)
    - Contains uppercase letter
    - Contains lowercase letter
    - Contains digit

    Args:
        password: Password to validate.

    Returns:
        Tuple of (is_valid, list of error messages).

    Example:
        ```python
        is_valid, errors = validate_password_strength("weak")
        if not is_valid:
            print(errors)  # ["パスワードは8文字以上必要です", ...]
        ```
    """
    errors: list[str] = []

    if len(password) < 8:
        errors.append("パスワードは8文字以上必要です")

    if not any(c.isupper() for c in password):
        errors.append("パスワードには大文字を含める必要があります")

    if not any(c.islower() for c in password):
        errors.append("パスワードには小文字を含める必要があります")

    if not any(c.isdigit() for c in password):
        errors.append("パスワードには数字を含める必要があります")

    return len(errors) == 0, errors
