from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.main import create_app


def test_lifespan_attaches_session_factory_without_connecting() -> None:
    """Motor uygulama başlarken kurulur ama veritabanına ilk sorguya kadar bağlanmaz."""
    with TestClient(create_app()) as client:
        session_factory = client.app.state.session_factory

        assert isinstance(session_factory, async_sessionmaker)
        assert client.get("/health").status_code == 200
