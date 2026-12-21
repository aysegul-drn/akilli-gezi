import pytest
from pydantic import ValidationError

from app.models.poi import PoiCategory
from app.schemas.common import Coordinate, PageParams
from app.schemas.poi import PoiListQuery
from app.schemas.user import LoginRequest, UserCreate, UserResponse


def test_coordinate_accepts_valid_range() -> None:
    coordinate = Coordinate(lat=41.0054, lng=28.9768)

    assert coordinate.lat == pytest.approx(41.0054)


@pytest.mark.parametrize(("lat", "lng"), [(91, 0), (-91, 0), (0, 181), (0, -181)])
def test_coordinate_rejects_out_of_range(lat: float, lng: float) -> None:
    with pytest.raises(ValidationError):
        Coordinate(lat=lat, lng=lng)


def test_page_params_defaults_and_limits() -> None:
    page = PageParams()

    assert page.limit == 20
    assert page.offset == 0
    with pytest.raises(ValidationError):
        PageParams(limit=101)
    with pytest.raises(ValidationError):
        PageParams(limit=0)


def test_poi_list_query_defaults_to_turkish() -> None:
    query = PoiListQuery()

    assert query.locale == "tr"
    assert query.category is None


def test_poi_list_query_rejects_unsupported_locale_and_extra_fields() -> None:
    with pytest.raises(ValidationError):
        PoiListQuery(locale="de")
    with pytest.raises(ValidationError):
        PoiListQuery(unknown="x")  # type: ignore[call-arg]


def test_poi_list_query_parses_category() -> None:
    query = PoiListQuery(category="historic_site", locale="en")

    assert query.category is PoiCategory.HISTORIC_SITE


# --- Kayıt ------------------------------------------------------------------------------

VALID_PASSWORD = "Guvenli-1234"


def _user(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "email": "test@example.com",
        "password": VALID_PASSWORD,
        "display_name": "Test",
    }
    data.update(overrides)
    return data


def test_user_create_normalizes_email_to_lowercase() -> None:
    user = UserCreate(**_user(email="Ayse.Gul@Example.COM", display_name="Ayşe"))  # type: ignore[arg-type]

    assert user.email == "ayse.gul@example.com"


@pytest.mark.parametrize("email", ["not-an-email", "a@", "@example.com"])
def test_user_create_rejects_invalid_email(email: str) -> None:
    with pytest.raises(ValidationError):
        UserCreate(**_user(email=email))  # type: ignore[arg-type]


def test_user_create_rejects_empty_display_name() -> None:
    with pytest.raises(ValidationError):
        UserCreate(**_user(display_name=""))  # type: ignore[arg-type]


def test_user_create_requires_password() -> None:
    with pytest.raises(ValidationError):
        UserCreate(email="test@example.com", display_name="Test")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    "password",
    ["kisa1", "sadece-harf", "12345678", "a" * 129],
)
def test_user_create_enforces_password_policy(password: str) -> None:
    with pytest.raises(ValidationError):
        UserCreate(**_user(password=password))  # type: ignore[arg-type]


def test_user_create_rejects_password_error_code_without_echoing_value() -> None:
    with pytest.raises(ValidationError) as excinfo:
        UserCreate(**_user(password="sadece-harf"))  # type: ignore[arg-type]

    codes = {error["type"] for error in excinfo.value.errors()}
    assert "password_weak" in codes


def test_user_create_sanitizes_display_name() -> None:
    user = UserCreate(**_user(display_name="<script>x</script>Ayşe  Yılmaz"))  # type: ignore[arg-type]

    assert user.display_name == "xAyşe Yılmaz"


def test_user_create_rejects_display_name_that_is_only_markup() -> None:
    with pytest.raises(ValidationError) as excinfo:
        UserCreate(**_user(display_name="<b></b>"))  # type: ignore[arg-type]

    assert "display_name_invalid" in {error["type"] for error in excinfo.value.errors()}


@pytest.mark.parametrize(
    ("raw", "normalized"),
    [
        ("+90 555 123 45 67", "+905551234567"),
        ("+90 (555) 123-45-67", "+905551234567"),
        ("+14155552671", "+14155552671"),
        ("", None),
        (None, None),
    ],
)
def test_user_create_normalizes_e164_phone(raw: str | None, normalized: str | None) -> None:
    user = UserCreate(**_user(phone_number=raw))  # type: ignore[arg-type]

    assert user.phone_number == normalized


@pytest.mark.parametrize("phone", ["05551234567", "+0555123", "+12345678901234567", "abc"])
def test_user_create_rejects_non_e164_phone(phone: str) -> None:
    with pytest.raises(ValidationError) as excinfo:
        UserCreate(**_user(phone_number=phone))  # type: ignore[arg-type]

    assert "phone_invalid" in {error["type"] for error in excinfo.value.errors()}


def test_user_create_forbids_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        UserCreate(**_user(is_admin=True))  # type: ignore[arg-type]


# --- Giriş ve yanıt ---------------------------------------------------------------------


def test_login_request_normalizes_email_and_caps_password_length() -> None:
    login = LoginRequest(email="Test@Example.com", password="x")

    assert login.email == "test@example.com"
    with pytest.raises(ValidationError):
        LoginRequest(email="test@example.com", password="x" * 129)


def test_user_response_excludes_secrets() -> None:
    assert "password_hash" not in UserResponse.model_fields
    assert "phone_number" not in UserResponse.model_fields
