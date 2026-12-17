import pytest
from core.formatting import parse_tr_number, format_tr_number
from core.calculator import FaturaGirdisi, tasarruf_simule_et
from config.theme import theme_css

@pytest.mark.parametrize("raw,expected", [("3.000.000,50",3000000.5),("3000000",3000000),("405.405,41",405405.41),("405405,41",405405.41),("200.000",200000),("125,5",125.5),("₺ 1.234,50 TL",1234.5)])
def test_parse(raw,expected): assert parse_tr_number(raw)==expected

@pytest.mark.parametrize("raw", ["abc","1.23.45","1,2,3", "", "1e300"])
def test_invalid(raw):
    with pytest.raises(ValueError): parse_tr_number(raw)

def test_format(): assert format_tr_number(1234567.89)=='1.234.567,89'

def test_simulator():
    g=FaturaGirdisi(100,1000,1000,100,200,.05,.2)
    sim=tasarruf_simule_et(g,.03)
    assert sim['fatura_dususu']==pytest.approx(sim['net_tasarruf']*1.05*1.2)
    assert sim['yillik_tasarruf']==pytest.approx(sim['fatura_dususu']*12)

def test_themes():
    assert '#0A1122' in theme_css('dark')
    assert '#F4F1EA' in theme_css('light')


def test_dark_calendar_and_kpi_styles():
    css=theme_css('dark')
    assert '#13203A' in css and '#192948' in css and '#FFD166' in css
    assert 'stDateInputCalendar' in css and 'stMetricValue' in css
