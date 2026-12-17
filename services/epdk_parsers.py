"""EPDK tarife ve kurul kararı dosyalarının ayrıştırılması."""
import re
from datetime import date
from docx import Document
from openpyxl import load_workbook

AYLAR = ['ocak','şubat','mart','nisan','mayıs','haziran','temmuz','ağustos','eylül','ekim','kasım','aralık']

def tarife_oku(dosya, gruplar):
    wb = load_workbook(dosya, data_only=True)
    ws = wb['Tarife Tablosu']
    baslik = ' '.join(str(c.value or '') for row in ws.iter_rows(min_row=1, max_row=5) for c in row)
    es = re.search(r'(\d{1,2})\s+(' + '|'.join(AYLAR) + r')\s+(\d{4})', baslik, re.I)
    tarih = date(int(es[3]), AYLAR.index(es[2].lower())+1, int(es[1])) if es else None
    satirlar, blok = [], None
    for r in ws.iter_rows(min_row=1, values_only=True):
        if len(r) < 9: continue
        if r[2]: blok = str(r[2]).strip()
        if blok and r[3] and isinstance(r[8], (float, int)):
            satirlar.append((blok, str(r[3]).strip(), round(r[8]*10, 6)))
    bedeller = {}
    for g in gruplar:
        if g['ad'] == 'İletim':
            bedeller[g['ad']] = 0.0
            continue
        blok = g['gerilim'] + ' ' + g['terim']
        ad = g['epdk_ad']
        bulunan = [v for b, n, v in satirlar if b == blok and (n == ad or n.startswith(ad + ' ('))]
        if not bulunan or len(set(bulunan)) != 1:
            raise ValueError(f"Tarife satırı eksik veya belirsiz: {g['ad']}")
        bedeller[g['ad']] = bulunan[0]
    return tarih, bedeller

def karar_oku(dosya):
    belge = Document(dosya)
    metin = '\n'.join(p.text for p in belge.paragraphs)
    no = re.search(r'Karar\s*No\s*:\s*(\d+)', metin, re.I)
    tarih = re.search(r'Karar\s*Tarihi\s*:\s*(\d{1,2})[./](\d{1,2})[./](\d{4})', metin, re.I)
    if not no or not tarih: raise ValueError('Karar numarası veya tarihi bulunamadı.')
    sonuc = {}
    for tablo in belge.tables:
        for row in tablo.rows[1:]:
            hucreler = [c.text.strip() for c in row.cells]
            if len(hucreler)<2: continue
            ay = hucreler[0].lower()
            if ay not in AYLAR: continue
            m = re.search(r'\b(20\d{2})\b', ' '.join(c.text for c in tablo.rows[0].cells))
            yil = int(m[1]) if m else int(tarih[3])
            sayi = hucreler[1].replace('.', '').replace(',', '.')
            sonuc[f'{yil}-{AYLAR.index(ay)+1:02}'] = float(sayi)
    if not sonuc: raise ValueError('Aylık YEKDEM tablosu bulunamadı.')
    return {'karar_no': no[1], 'karar_tarihi': date(int(tarih[3]),int(tarih[2]),int(tarih[1])).isoformat(), 'aylar': sonuc}


def karar_birlestir(veriler: dict, karar: dict) -> None:
    """Yalnızca yeni veya aynı tarihli kararlarla aylık tahmini günceller."""
    yeni=karar['karar_tarihi']
    for ay,deger in karar['aylar'].items():
        row=veriler.setdefault(ay,{})
        eski=row.get('epdk_karar_tarihi')
        if row.get('epdk') is None or not eski or yeni>=eski:
            row.update(epdk=deger,epdk_karar_tarihi=yeni,epdk_karar_no=karar['karar_no'])
