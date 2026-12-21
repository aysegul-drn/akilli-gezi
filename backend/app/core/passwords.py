"""Argon2id ile şifre hashleme.

Parametreler OWASP önerisine yakındır (bellek 64 MiB, 3 tur, 4 paralellik). Hash'ler
`$argon2id$` önekiyle saklanır; düz metin veya zayıf algoritma kullanılmaz.
Argon2 CPU/bellek yoğundur; çağıran taraf bu fonksiyonları `asyncio.to_thread` ile
çalıştırarak olay döngüsünü bloklamaz.
"""

from functools import lru_cache

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError


@lru_cache
def _hasher() -> PasswordHasher:
    return PasswordHasher(
        time_cost=3,
        memory_cost=65_536,
        parallelism=4,
        hash_len=32,
        salt_len=16,
        type=Type.ID,
    )


def hash_password(password: str) -> str:
    return _hasher().hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Eşleşmezse veya hash bozuksa `False` döner; istisna dışarı sızmaz."""
    try:
        return _hasher().verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """Parametreler yükseltildiğinde giriş sırasında yeniden hashlemek için."""
    try:
        return _hasher().check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


@lru_cache
def dummy_password_hash() -> str:
    """Kullanıcı bulunamadığında da aynı süre harcansın diye (zamanlama saldırısı önlemi)."""
    return _hasher().hash("dummy-password-for-timing-equalization")
