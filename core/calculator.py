"""Bee referans formülleri; arayüz ve dosya sisteminden bağımsızdır."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class FaturaGirdisi:
    tuketim: float
    fatura: float
    ptf: float
    yekdem: float
    dagitim: float
    btv: float
    kdv: float
    guc: float = 0
    reaktif: float = 0
    asim: float = 0
    diger: float = 0


def hesapla(g: FaturaGirdisi) -> dict:
    """TL/MWh girdilerini TL/kWh'ye dönüştürerek komisyonu hesapla."""
    if not all(isfinite(v) for v in vars(g).values()):
        raise ValueError('Tüm girdiler sonlu sayı olmalıdır.')
    if g.tuketim <= 0 or g.fatura <= 0:
        raise ValueError('Tüketim ve fatura sıfırdan büyük olmalıdır.')
    if min(g.guc, g.reaktif, g.asim, g.ptf, g.yekdem, g.dagitim) < 0:
        raise ValueError('Güç, reaktif, aşım ve maliyetler negatif olamaz.')
    if not 0 <= g.btv <= 1 or not 0 <= g.kdv <= 1:
        raise ValueError('Vergi oranları 0 ile 1 arasında olmalıdır.')
    e16 = g.fatura / g.tuketim
    e17 = (g.guc + g.reaktif + g.asim + g.diger) * (1 + g.kdv) / g.tuketim
    e18 = e16 - e17
    e20, e21, e22 = g.ptf / 1000, g.yekdem / 1000, g.dagitim / 1000
    e23 = (e20 + e21) * g.btv
    e24 = (e20 + e21 + e22 + e23) * g.kdv
    e26 = e18 - (e20 + e21 + e22 + e23 + e24)
    e27 = e26 - e26 / (1 + g.kdv)
    e28 = (e26 - e27) - ((e26 - e27) / (1 + g.btv))
    e29 = e26 - e27 - e28
    e30 = e29 / (e20 + e21) if e20 + e21 else 0.0
    return {**{f'E{k}': v for k, v in [(16,e16),(17,e17),(18,e18),(20,e20),(21,e21),(22,e22),(23,e23),(24,e24),(26,e26),(27,e27),(28,e28),(29,e29),(30,e30)]},
            'toplam_komisyon': e29 * g.tuketim, 'piyasa_alti_tedarik': e29 < 0,
            'uyari': 'PTF ve YEKDEM toplamı sıfır.' if not e20 + e21 else None}


def tasarruf_simule_et(g: FaturaGirdisi, hedef_orani: float) -> dict:
    """Hedef komisyonun dönemlik ve 12 dönemlik etkisini hesaplar."""
    import math
    if not math.isfinite(hedef_orani) or not 0 <= hedef_orani <= 1:
        raise ValueError("Hedef komisyon oranı %0 ile %100 arasında olmalıdır.")
    sonuc = hesapla(g)
    hedef = (g.ptf + g.yekdem) / 1000 * hedef_orani
    birim = sonuc['E29'] - hedef
    net = birim * g.tuketim
    brut = net * (1 + g.btv) * (1 + g.kdv)
    return {'hedef_birim': hedef, 'birim_tasarruf': birim, 'net_tasarruf': net,
            'fatura_dususu': brut, 'fatura_dususu_orani': brut / g.fatura,
            'yillik_tasarruf': brut * 12}
