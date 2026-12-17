"""EPİAŞ CAS ve Şeffaflık veri istemcisi."""
from datetime import date, datetime, timedelta
import os
import time
import requests
import streamlit as st

BASE = 'https://seffaflik.epias.com.tr/electricity-service/v1/'
CAS = 'https://giris.epias.com.tr/cas/v1/tickets'

def credentials():
    try:
        s = st.secrets
        epias = s.get('epias', {})
        return (epias.get('username') or s.get('EPIAS_USERNAME') or os.getenv('EPIAS_USERNAME'), epias.get('password') or s.get('EPIAS_PASSWORD') or os.getenv('EPIAS_PASSWORD'))
    except (FileNotFoundError, KeyError):
        return os.getenv('EPIAS_USERNAME'), os.getenv('EPIAS_PASSWORD')

class EpiasError(Exception):
    pass

class EpiasClient:
    def __init__(self, username, password, session=None):
        self.username, self.password = username, password
        self.session = session or requests.Session()
        self.token, self.expires = None, 0

    def authenticate(self):
        if not self.username or not self.password: raise EpiasError('EPİAŞ kullanıcı bilgileri tanımlanmamış.')
        try:
            r = self.session.post(CAS, data={'username':self.username,'password':self.password}, headers={'Accept':'text/plain', 'Content-Type':'application/x-www-form-urlencoded'}, timeout=20)
            if r.status_code == 401:
                raise EpiasError('EPİAŞ kimlik doğrulamasını reddetti (HTTP 401); hesap bilgilerini veya hesap durumunu kontrol edin.')
            r.raise_for_status()
            token = r.text.strip()
            if not token.startswith('TGT-'): raise EpiasError('EPİAŞ oturum yanıtı geçersiz.')
            self.token, self.expires = token, time.monotonic() + 5400
        except requests.RequestException:
            raise EpiasError('EPİAŞ kimlik doğrulaması başarısız.') from None

    def post(self, path, payload):
        if not self.token or time.monotonic() >= self.expires: self.authenticate()
        try:
            r = self.session.post(BASE+path, json=payload, headers={'TGT':self.token}, timeout=45)
            if r.status_code == 401:
                self.authenticate()
                r = self.session.post(BASE+path, json=payload, headers={'TGT':self.token}, timeout=45)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            raise EpiasError('EPİAŞ verisi alınamadı; bağlantı ve yetkilerinizi kontrol edin.') from None

    def all_items(self, path, payload):
        items, number = [], 1
        while True:
            data = self.post(path, {**payload, 'page': {'number': number, 'size': 10000}})
            batch = data.get('items', [])
            items.extend(batch)
            page = data.get('page') or {}
            total = page.get('total')
            if total is None or len(items) >= total:
                return items
            if not batch or number >= 10000:
                raise EpiasError('EPİAŞ sayfalı verisi eksik döndü.')
            number += 1

    def ptf_detay(self, baslangic, bitis):
        if bitis < baslangic: raise EpiasError('Son okuma ilk okumadan önce olamaz.')
        payload = {'startDate':f'{baslangic}T00:00:00+03:00','endDate':f'{bitis}T23:00:00+03:00'}
        items = self.all_items('markets/dam/data/mcp', payload)
        hours = {}
        for item in items:
            try:
                dt = datetime.fromisoformat(item['date'].replace('Z','+00:00'))
                hour = int(str(item['hour']).split(':')[0]) if item.get('hour') is not None else dt.hour
                if 0 <= hour < 24 and baslangic <= dt.date() <= bitis: hours[(dt.date(), hour)] = float(item['price'])
            except (ValueError, KeyError, TypeError): continue
        if not hours: raise EpiasError('Seçilen dönem için EPİAŞ PTF verisi bulunamadı.')
        days = len({k[0] for k in hours})
        missing = (bitis-baslangic).days+1-days
        warning = f'{days} günün verisi çekildi, kalan {missing} gün henüz oluşmadı.' if missing else None
        if len(hours) < days*24:
            warning = (warning or '') + f' Bazı günlerde saatlik kayıt eksik ({len(hours)} saat).'
        return sum(hours.values())/len(hours), warning, [(day.isoformat(), hour, price) for (day, hour), price in sorted(hours.items())]

    def ptf(self, baslangic, bitis):
        ortalama, uyari, kayitlar = self.ptf_detay(baslangic, bitis)
        return ortalama, uyari, len(kayitlar)

    def yekdem(self, baslangic, bitis):
        payload = {'startDate':f'{baslangic}T00:00:00+03:00','endDate':f'{bitis}T00:00:00+03:00'}
        items = self.all_items('renewables/data/unit-cost', payload)
        result = {}
        for item in sorted(items, key=lambda x: x.get('version') or ''):
            if item.get('period') and item.get('supplierUnitCost') is not None:
                result[item['period'][:7]] = float(item['supplierUnitCost'])
        return result

@st.cache_resource(show_spinner=False)
def _client(username, password):
    return EpiasClient(username, password)

@st.cache_data(ttl=900, show_spinner=False)
def cached_ptf(baslangic, bitis, username, password):
    return _client(username, password).ptf(baslangic, bitis)

@st.cache_data(ttl=900, show_spinner=False)
def cached_yekdem(baslangic, bitis, username, password):
    return _client(username, password).yekdem(baslangic, bitis)


@st.cache_data(ttl=900, show_spinner=False)
def cached_ptf_detay(baslangic, bitis, username, password):
    """Ortalama ile birlikte doğrulanmış saatlik kayıtları getirir."""
    return _client(username, password).ptf_detay(baslangic, bitis)
