from streamlit.testing.v1 import AppTest
from pathlib import Path


def test_sayfalar_ve_ornek_fatura():
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py').run(timeout=60)
    assert len(app.tabs)==3 and not app.exception
    next(b for b in app.button if b.label=='Örnek Fatura ile Dene').click().run(timeout=60)
    next(b for b in app.button if b.label=='Hesapla').click().run(timeout=60)
    assert not app.exception and not app.error
    metrics={m.label:m.value for m in app.metric}
    assert metrics['Toplam Net Komisyon (TL)']=='110.876,96'
    labels={item.proto.label for item in app.get('download_button')}
    assert {'Excel Raporu İndir (.xlsx)','PDF Özeti İndir (.pdf)'} <= labels
    assert not any(b.label in ('Kıyaslamaya Ekle','Vergi Oranlarını Kaydet','Dönem Bedellerini Kaydet') for b in app.button)


def test_turkce_giris_ve_karanlik_tema():
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py').run(timeout=60)
    app.toggle[0].set_value(True).run(timeout=60)
    assert app.session_state['theme_mode']=='dark' and not app.exception
    next(t for t in app.text_input if t.label=='Tüketim (kWh)').set_value('405.405,41').run(timeout=60)
    next(t for t in app.text_input if t.label=='Fatura Toplamı (KDV Dahil, TL)').set_value('3.000.000,00').run(timeout=60)
    assert app.session_state['tuketim']=='405.405,41' and app.session_state['fatura']=='3.000.000,00'
    next(b for b in app.button if b.label=='Örnek Fatura ile Dene').click().run(timeout=60)
    next(b for b in app.button if b.label=='Hesapla').click().run(timeout=60)
    assert not app.exception and not any(m.label=='Tahmini Yıllık Tasarruf' for m in app.metric)
    next(r for r in app.radio if r.label=='Analiz Türü').set_value('Toplu Fatura Analizi (Excel)').run(timeout=60)
    assert not app.exception and any(b.label=='Toplu Faturaları Hesapla' for b in app.button)
