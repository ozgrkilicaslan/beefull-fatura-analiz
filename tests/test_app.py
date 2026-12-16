from streamlit.testing.v1 import AppTest
from pathlib import Path

def test_sayfalar_ve_ornek_fatura():
    app=AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py').run(timeout=60)
    assert len(app.tabs)==4 and not app.exception
    app.button[0].click().run(timeout=60)
    app.button[1].click().run(timeout=60)
    assert not app.exception and not app.error
    metrics={m.label:m.value for m in app.metric}
    assert metrics['Toplam Net Komisyon']=='110.876,99 ₺'
    labels={item.proto.label for item in app.get('download_button')}
    assert {'Excel Raporu İndir','PDF Özeti İndir'} <= labels
    next(b for b in app.button if b.label=='Kıyaslamaya Ekle').click().run(timeout=60)
    assert not app.exception
    assert len(app.session_state['history']) == 1
