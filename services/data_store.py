"""Gün ağırlıklı kaynak çözümleme."""
from datetime import date, timedelta
import json
from pathlib import Path
import os
import tempfile

DATA = Path(__file__).resolve().parents[1] / 'data'

def oku(ad):
    return json.loads((DATA / ad).read_text(encoding='utf-8'))

def yaz(ad, veri):
    if ad not in {'abone_gruplari.json','dagitim_tarifeleri.json','yekdem.json','tedarik_odemeleri.json'}:
        raise ValueError('Geçersiz veri dosyası.')
    content = json.dumps(veri, ensure_ascii=False, indent=2, allow_nan=False)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=DATA, delete=False) as f:
        temp = f.name
        f.write(content)
    os.replace(temp, DATA / ad)
    # GitHub eşitlemesi yalnızca açıkça yapılandırıldığında etkinleşir.
    try:
        import streamlit as st
        cfg = dict(st.secrets.get('github', {}))
    except (FileNotFoundError, KeyError):
        cfg = {}
    if cfg and all(cfg.get(k) for k in ('token', 'repo', 'branch')):
        from services.github_sync import sync_file
        sync_file('data/' + ad, content.encode('utf-8'), cfg)


def gunler(baslangic: date, bitis: date):
    if bitis < baslangic:
        raise ValueError('Son okuma ilk okumadan önce olamaz.')
    for n in range((bitis - baslangic).days + 1):
        yield baslangic + timedelta(days=n)


def yekdem_ortalama(baslangic: date, bitis: date, veriler: dict, mod: str = 'otomatik'):
    secimler = []
    for gun in gunler(baslangic, bitis):
        ay = gun.strftime('%Y-%m')
        r = veriler.get(ay, {})
        mevcut = r.get('gerceklesen')
        tahminler = [r.get('ck'), r.get('epdk')]
        tahminler = [x for x in tahminler if x is not None]
        if mod == 'otomatik':
            deger = mevcut if mevcut is not None else max(tahminler, default=None)
        elif mod == 'max':
            deger = max(tahminler, default=None)
        else:
            deger = r.get(mod)
        if deger is None:
            raise ValueError(f'{ay} için seçili YEKDEM verisi bulunamadı.')
        secimler.append(deger)
    return sum(secimler) / len(secimler)


def dagitim_ortalama(baslangic: date, bitis: date, donemler: list, grup: str):
    donemler = sorted(donemler, key=lambda d: d['baslangic'])
    if not donemler:
        raise ValueError('Tarife dönemi bulunamadı.')
    toplam, eski, sayi = 0., False, 0
    for gun in gunler(baslangic, bitis):
        uygun = [d for d in donemler if d['baslangic'] <= gun.isoformat()]
        if not uygun:
            eski = True
        donem = uygun[-1] if uygun else donemler[0]
        toplam += donem['bedeller'][grup]
        sayi += 1
    return toplam / sayi, eski
