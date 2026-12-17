from datetime import date
import pytest
from core.calculator import FaturaGirdisi, hesapla
from core.batch_processor import toplu_hesapla
from services.data_store import dagitim_ortalama, yekdem_ortalama


def ornek():
    return FaturaGirdisi(405405.4054054054, 3000000, 2925, 429.16, 2420, .05, .10, guc=200000)


def test_excel_ornegi():
    r = hesapla(ornek())
    for k, v in {'E16':7.4,'E17':.542666667,'E18':6.857333333,'E23':.167708,'E24':.5941868,'E26':.321278533,'E27':.029207139,'E28':.013908162,'E29':.278163232,'E30':.082930818}.items():
        assert r[k] == pytest.approx(v, abs=1e-9)
    assert r['toplam_komisyon'] == pytest.approx(112768.88, abs=.01)
    assert toplu_hesapla([ornek()])[0] == r


def test_gecersiz_ve_negatif():
    with pytest.raises(ValueError):
        hesapla(FaturaGirdisi(0, 1, 0, 0, 0, 0, 0))
    assert hesapla(FaturaGirdisi(1, 1, 3000, 0, 0, 0, 0))['piyasa_alti_tedarik']
    assert hesapla(FaturaGirdisi(1, 1, 0, 0, 0, 0, 0))['uyari']


def test_agirliklar():
    veri = {'2026-10': {'ck': 100, 'epdk': 150, 'gerceklesen': None}, '2026-11': {'ck': 400, 'epdk': 200, 'gerceklesen': 300}}
    assert yekdem_ortalama(date(2026,10,15), date(2026,11,15), veri) == pytest.approx((17*150+15*300)/32)
    d = [{'baslangic':'2026-01-01','bedeller':{'A':100}}, {'baslangic':'2026-04-04','bedeller':{'A':200}}]
    assert dagitim_ortalama(date(2026,4,1), date(2026,4,10), d, 'A') == (170, False)
    assert dagitim_ortalama(date(2025,12,31), date(2025,12,31), d, 'A') == (100, True)
