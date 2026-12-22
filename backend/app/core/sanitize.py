"""Kullanıcı girdisi için XSS önleyici temizleme.

Kural: düz metin alanlarından HTML etiketleri ve denetim karakterleri çıkarılır.
Veritabanına ham metin yazılır ve HTML olarak asla render edilmez; çıktı tarafında
React metni otomatik kaçışlar (`dangerouslySetInnerHTML` kullanılmaz).
"""

import re

_TAG_PATTERN = re.compile(r"<[^>]*>")
_CONTROL_PATTERN = re.compile(r"[\x00-\x1f\x7f]")


def sanitize_plain_text(value: str) -> str:
    without_tags = _TAG_PATTERN.sub("", value)
    without_controls = _CONTROL_PATTERN.sub(" ", without_tags)
    return " ".join(without_controls.split())
