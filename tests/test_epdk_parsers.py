from pathlib import Path
from services.data_store import oku
from services.epdk_parsers import tarife_oku, karar_oku
import pytest

P = Path(__file__).resolve().parents[1] / 'Gerekli'

@pytest.mark.skipif(not list(P.glob('*0bd2da5220923.xlsx')), reason='Yerel kaynak Excel Git deposuna dahil değildir')
def test_resmi_tarife():
    tarih, degerler = tarife_oku(next(P.glob('*0bd2da5220923.xlsx')), oku('abone_gruplari.json'))
    assert tarih.isoformat() == '2026-04-04'
    assert degerler == oku('dagitim_tarifeleri.json')[0]['bedeller']
    assert len(degerler) == 17 and degerler['İletim'] == 0

@pytest.mark.skipif(not list(P.glob('*cd0f8c2457664.docx')), reason='Yerel kaynak DOCX Git deposuna dahil değildir')
def test_resmi_karar():
    doc = karar_oku(next(P.glob('*cd0f8c2457664.docx')))
    assert doc['karar_no']=='14718' and doc['karar_tarihi']=='2026-07-02'
    assert doc['aylar']=={'2026-07':423.99,'2026-08':450.45,'2026-09':581.14,'2026-10':526.39,'2026-11':488.86,'2026-12':393.75}
    data=oku('yekdem.json')
    assert all(data[k]['epdk']==v for k,v in doc['aylar'].items())

def test_kaynak_butunlugu():
    groups=oku('abone_gruplari.json'); pays=oku('tedarik_odemeleri.json')['kayitlar']
    assert len(groups)==17 and len(pays)==120
    assert pays[0]['ay']=='2026-01' and pays[-1]['ay']=='2035-12'
