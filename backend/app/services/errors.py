class AppError(Exception):
    """Uygulama hatalarının temel sınıfı.

    `code` istemciye giden kararlı, makine-okunur kodtur (frontend bunu Türkçe metne çevirir).
    Teknik ayrıntı veya iç mesaj sızdırılmaz.
    """

    status_code: int = 400
    code: str = "app_error"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class RegistrationFailedError(AppError):
    """Kayıt tamamlanamadı. E-posta zaten kayıtlıysa da bu genel hata döner (enumeration önleme)."""

    status_code = 400
    code = "registration_failed"


class InvalidCredentialsError(AppError):
    """E-posta veya şifre hatalı. Hangisinin yanlış olduğu belirtilmez."""

    status_code = 401
    code = "invalid_credentials"


class NotAuthenticatedError(AppError):
    status_code = 401
    code = "not_authenticated"


class RateLimitedError(AppError):
    status_code = 429
    code = "too_many_attempts"


class CsrfError(AppError):
    status_code = 403
    code = "csrf_failed"


class RouteNotFoundError(AppError):
    """OSRM bu noktalar arasında yol bulamadı (ör. yol ağının dışında kalan nokta)."""

    status_code = 422
    code = "route_not_found"


class RoutingUnavailableError(AppError):
    """Rota motoru (OSRM) yanıt vermiyor ya da beklenmeyen bir yanıt döndürdü."""

    status_code = 503
    code = "routing_unavailable"
