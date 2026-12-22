import pytest
from pydantic import ValidationError

from app.models.poi import PoiCategory
from app.schemas.common import Coordinate, PageParams
from app.schemas.poi import PoiListQuery
from app.schemas.user import UserCreate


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


def test_user_create_normalizes_email_to_lowercase() -> None:
    user = UserCreate(email="Ayse.Gul@Example.COM", display_name="Ayşe")

    assert user.email == "ayse.gul@example.com"


@pytest.mark.parametrize("email", ["not-an-email", "a@", "@example.com"])
def test_user_create_rejects_invalid_email(email: str) -> None:
    with pytest.raises(ValidationError):
        UserCreate(email=email, display_name="Test")


def test_user_create_rejects_empty_display_name() -> None:
    with pytest.raises(ValidationError):
        UserCreate(email="test@example.com", display_name="")
