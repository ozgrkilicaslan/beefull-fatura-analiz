"""Yerel referans belgelerinden başlangıç verilerini üretir."""
from pathlib import Path
import json
from datetime import datetime
from openpyxl import load_workbook
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
KAYNAK = ROOT / 'Gerekli'
DATA = ROOT / 'data'
AYLAR = ['ocak','şubat','mart','nisan','mayıs','haziran','temmuz','ağustos','eylül','ekim','kasım','aralık']


def kaydet(ad, deger):
    DATA.mkdir(exist_ok=True)
    (DATA / ad).write_text(json.dumps(deger, ensure_ascii=False, indent=2), encoding='utf-8')


def uret():
    kurallar = load_workbook(KAYNAK / 'beefull kurallar.xlsx', data_only=True)
    aboneler = []
    for row in kurallar['Abone Tarifeleri'].iter_rows(min_row=2, values_only=True):
        if row[2] == 'Grup düzeyi' and row[0] != 'İletim':
            continue
        aboneler.append({'ad': row[0], 'sinif': row[1], 'terim': row[2], 'gerilim': row[3], 'btv': row[4]/100, 'kdv': row[5]/100, 'dagitim': row[6], 'epdk_ad': row[10]})
    assert len(aboneler) == 17
    resmi = load_workbook(next(KAYNAK.glob('*0bd2da5220923.xlsx')), data_only=True)['Tarife Tablosu']
    bedeller = {}
    for a in aboneler:
        if a['ad'] == 'İletim':
            bedeller[a['ad']] = 0.0
            continue
        blok = a['gerilim'] + ' ' + a['terim']
        aktif = None
        eslesme = []
        for r in resmi.iter_rows(min_row=7, max_row=25, values_only=True):
            aktif = r[2] or aktif
            isim = r[3] or ''
            if aktif == blok and (isim == a['epdk_ad'] or isim.startswith(a['epdk_ad'] + ' (')):
                eslesme.append(round(r[8] * 10, 6))
        if not eslesme or len(set(eslesme)) != 1:
            raise ValueError(f"Belirsiz EPDK eşleşmesi: {a['ad']} {eslesme}")
        if abs(eslesme[0] - a['dagitim']) > 1e-7:
            raise ValueError(f"EPDK ve kurallar dosyası uyuşmuyor: {a['ad']}")
        bedeller[a['ad']] = eslesme[0]
    # Mevcut gerçekleşen verileri koru; resmi kararları tarih sırasıyla uygula.
    from services.epdk_parsers import karar_oku, karar_birlestir
    from services.ck_parser import ck_yekdem_oku
    existing = DATA / 'yekdem.json'
    yekdem = json.loads(existing.read_text(encoding='utf-8')) if existing.exists() else {}
    decisions = sorted((karar_oku(f) for f in KAYNAK.glob('_PortalAdmin*.docx')), key=lambda d: d['karar_tarihi'])
    for decision in decisions: karar_birlestir(yekdem, decision)
    candidates = list(KAYNAK.glob('2026-2027*.xlsx'))
    if candidates:
        for scenario, values in ck_yekdem_oku(candidates[0]).items():
            for month, value in values.items(): yekdem.setdefault(month, {})[scenario] = value
    for row in yekdem.values():
        for key in ('gerceklesen', 'epdk', 'ck_senaryo_1', 'ck_senaryo_2'): row.setdefault(key, None)
    odemeler = []
    for r in kurallar['Tedarik Ödemeleri'].iter_rows(min_row=2, values_only=True):
        odemeler.append({'ay': r[1], 'yekdem': r[2].date().isoformat(), 'dagitim': r[3].date().isoformat(), 'btv': r[4].date().isoformat(), 'kalan': r[5].date().isoformat()})
    assert len(odemeler) == 120
    kaydet('abone_gruplari.json', aboneler)
    kaydet('dagitim_tarifeleri.json', [{'baslangic': '2026-04-04', 'bedeller': bedeller}])
    kaydet('yekdem.json', yekdem)
    kaydet('tedarik_odemeleri.json', {'kurallar': list(next(kurallar['Tedarik Ödemeleri'].iter_rows(min_row=2, max_row=2, values_only=True))[6:9]), 'kayitlar': odemeler})
    print(f'{len(aboneler)} grup EPDK ve kurallar ile eşleşti; {len(odemeler)} ödeme kaydı ve {len(yekdem)} YEKDEM ayı üretildi.')


if __name__ == '__main__':
    uret()
