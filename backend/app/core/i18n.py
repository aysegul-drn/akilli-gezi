from typing import Literal

# Desteklenen diller. Yeni dil eklemek için bu tuple, Locale tipi ve veri (seed) güncellenir.
SUPPORTED_LOCALES: tuple[str, ...] = ("tr", "en")
DEFAULT_LOCALE = "tr"

Locale = Literal["tr", "en"]
