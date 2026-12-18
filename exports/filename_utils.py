"""İstanbul saatine göre güvenli dışa aktarım dosya adları."""
from datetime import datetime, timedelta, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def build_timestamped_filename(prefix: str, extension: str, now: datetime | None = None) -> str:
    """Verilen zamanı İstanbul'a çevirerek dosya adı oluşturur."""
    try:
        istanbul = ZoneInfo('Europe/Istanbul')
    except ZoneInfoNotFoundError:
        istanbul = timezone(timedelta(hours=3))
    if now is None:
        now = datetime.now(istanbul)
    elif now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('Zaman bilgisi saat dilimi içermelidir.')
    safe_prefix = re.sub(r'[^A-Za-z0-9_-]+', '_', prefix).strip('_') or 'Beefull'
    safe_extension = extension.lstrip('.').lower()
    if not re.fullmatch(r'[a-z0-9]+', safe_extension):
        raise ValueError('Geçersiz dosya uzantısı.')
    return f"{safe_prefix}_{now.astimezone(istanbul):%Y%m%d_%H%M%S}.{safe_extension}"
