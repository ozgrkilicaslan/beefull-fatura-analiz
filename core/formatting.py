"""Türkçe sayı ayrıştırma ve gösterim araçları."""
import math
import re


def parse_tr_number(raw: str) -> float:
    """Türkçe biçimli sayıyı doğrulayarak sayıya dönüştürür."""
    value = re.sub(r"(?i)tl/mwh|kwh|mwh|tl|₺|\s", "", str(raw))
    if not value or not re.fullmatch(r"[+-]?[0-9.,]+", value):
        raise ValueError("Geçerli bir sayı girin. Örnek: 1.234,56")
    sign = value[0] if value[0] in "+-" else ""
    value = value[len(sign):]
    if "," in value:
        parts = value.split(",")
        if len(parts) != 2 or not parts[1].isdigit():
            raise ValueError("Ondalık kısmı virgülden sonra girin.")
        integer, fraction = parts
        if "." in integer and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+", integer):
            raise ValueError("Binlik ayırıcıları kontrol edin.")
        number = sign + integer.replace(".", "") + "." + fraction
    elif "." in value:
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", value):
            number = sign + value.replace(".", "")
        elif re.fullmatch(r"\d+\.\d{1,2}", value):
            number = sign + value
        else:
            raise ValueError("Binlik ayırıcıları kontrol edin.")
    else:
        number = sign + value
    try:
        result = float(number)
    except ValueError:
        raise ValueError("Geçerli bir sayı girin.") from None
    if not math.isfinite(result):
        raise ValueError("Sayı sonlu olmalıdır.")
    return result


def format_tr_number(val: float, decimals: int = 2) -> str:
    """Sayıyı nokta binlik ve virgül ondalık ayracı ile gösterir."""
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
