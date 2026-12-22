import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic_core import PydanticCustomError

from app.core.sanitize import sanitize_plain_text

PASSWORD_MIN_LENGTH = 8
# Üst sınır: Argon2 uzun girdilerde gereksiz CPU harcamasını (DoS) önler.
PASSWORD_MAX_LENGTH = 128
DISPLAY_NAME_MAX_LENGTH = 100
# E.164: "+" ile başlar, ülke kodu 1-9 ile başlar, toplam en fazla 15 rakam.
E164_PATTERN = re.compile(r"\+[1-9]\d{1,14}")
# Kullanıcılar telefonu boşluk, tire ve parantezle yazabilir; doğrulamadan önce çıkarılır.
_PHONE_SEPARATORS = re.compile(r"[\s()\-.]")
_LETTER = re.compile(r"[A-Za-z]")
_DIGIT = re.compile(r"\d")


class UserCreate(BaseModel):
    """İstek şeması: kayıt. Şifre Argon2id ile hashlenir; yanıtlara asla dönmez."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)
    display_name: str = Field(min_length=1, max_length=DISPLAY_NAME_MAX_LENGTH)
    phone_number: str | None = Field(default=None, max_length=24)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def check_password_policy(cls, value: str) -> str:
        if not _LETTER.search(value) or not _DIGIT.search(value):
            raise PydanticCustomError("password_weak", "Şifre harf ve rakam içermeli")
        return value

    @field_validator("display_name")
    @classmethod
    def sanitize_display_name(cls, value: str) -> str:
        cleaned = sanitize_plain_text(value)
        if not cleaned:
            raise PydanticCustomError("display_name_invalid", "Ad geçerli değil")
        return cleaned

    @field_validator("phone_number", mode="before")
    @classmethod
    def strip_phone_separators(cls, value: object) -> object:
        if isinstance(value, str):
            compact = _PHONE_SEPARATORS.sub("", value.strip())
            return compact or None
        return value

    @field_validator("phone_number")
    @classmethod
    def check_e164(cls, value: str | None) -> str | None:
        if value is not None and not E164_PATTERN.fullmatch(value):
            raise PydanticCustomError("phone_invalid", "Telefon E.164 biçiminde olmalı")
        return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    # Giriş için yalnızca üst sınır uygulanır; kural kontrolü kayıt sırasında yapılmıştır.
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class UserResponse(BaseModel):
    """Yanıt şeması: hassas alan (şifre hash'i, telefon) içermez."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    created_at: datetime
