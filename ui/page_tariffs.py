"""Tarife ve vergi yönetimi."""
import json
from datetime import date
import pandas as pd
import streamlit as st
from services.data_store import oku, yaz
from services.epdk_parsers import tarife_oku
from ui.components import show_table

def download(ad, data, label):
    st.download_button(label,json.dumps(data,ensure_ascii=False,indent=2),file_name=ad,mime='application/json')

def tax_rows(gruplar, bedeller):
    return [{'Abone Grubu':g['ad'],'Tarife Sınıfı':g['sinif'],'Terim Yapısı':g['terim'],'Gerilim':g['gerilim'],'BTV (%)':g['btv']*100,'KDV (%)':g['kdv']*100,'Dağıtım Bedeli (TL/MWh)':bedeller[g['ad']],'Dağıtım Bedeli (TL/kWh)':bedeller[g['ad']]/1000,'EPDK Karşılığı':g['epdk_ad']} for g in gruplar]

def apply_taxes(gruplar, rows):
    by_name={row['Abone Grubu']:row for row in rows}
    if set(by_name)!={g['ad'] for g in gruplar}: raise ValueError('Abone grupları değiştirilemez.')
    rates={}
    for group in gruplar:
        row=by_name[group['ad']]
        for col,key in [('BTV (%)','btv'),('KDV (%)','kdv')]:
            value=float(row[col])
            if not 0 <= value <= 100: raise ValueError('BTV ve KDV oranları %0 ile %100 arasında olmalıdır.')
            rates[(group['ad'],key)]=value/100
    for group in gruplar:
        for key in ('btv','kdv'): group[key]=rates[(group['ad'],key)]
    return gruplar

def render():
    st.subheader('Tarife ve Vergi Oranları')
    gruplar=oku('abone_gruplari.json'); periods=oku('dagitim_tarifeleri.json')
    selected=st.selectbox('Tarife Dönemi',sorted(p['baslangic'] for p in periods))
    current=next(p for p in periods if p['baslangic']==selected)
    st.caption('Oranları yüzde olarak düzenleyin. Değişiklikler bu uygulamadaki tüm kullanıcıları etkiler.')
    if st.session_state.get('theme_mode') == 'dark':
        show_table(tax_rows(gruplar,current['bedeller']))
        group_name=st.selectbox('Düzenlenecek Abone Grubu', [g['ad'] for g in gruplar], key='dark_tax_group')
        group=next(g for g in gruplar if g['ad']==group_name)
        btv=st.number_input('BTV (%)',min_value=0.0,max_value=100.0,value=float(group['btv']*100),key='dark_btv_'+group_name)
        kdv=st.number_input('KDV (%)',min_value=0.0,max_value=100.0,value=float(group['kdv']*100),key='dark_kdv_'+group_name)
        if st.button('Vergi Oranlarını Kaydet'):
            group['btv']=btv/100; group['kdv']=kdv/100; yaz('abone_gruplari.json',gruplar); st.success('Vergi oranları kaydedildi.')
    else:
        edited=st.data_editor(pd.DataFrame(tax_rows(gruplar,current['bedeller'])),disabled=['Abone Grubu','Tarife Sınıfı','Terim Yapısı','Gerilim','Dağıtım Bedeli (TL/MWh)','Dağıtım Bedeli (TL/kWh)','EPDK Karşılığı'],key='group_editor',hide_index=True)
        if st.button('Vergi Oranlarını Kaydet'):
            try: yaz('abone_gruplari.json',apply_taxes(gruplar,edited.to_dict('records'))); st.success('Vergi oranları kaydedildi.')
            except (ValueError,TypeError): st.error('BTV ve KDV oranları %0 ile %100 arasında olmalıdır.')
    upload=st.file_uploader('EPDK Tarife Tablosu Yükle',type=['xlsx'])
    if upload:
        try:
            parsed,values=tarife_oku(upload,gruplar)
            start=st.date_input('Geçerlilik Başlangıcı',value=parsed or date.today())
            if st.button('Yüklenen Tarifeyi Kaydet'):
                periods=[p for p in periods if p['baslangic']!=start.isoformat()]+[{'baslangic':start.isoformat(),'bedeller':values}]
                yaz('dagitim_tarifeleri.json',periods); st.rerun()
        except Exception: st.error('Tarife tablosu okunamadı. Dosya biçimini ve grupları kontrol edin.')
    df=pd.DataFrame([{'Abone Grubu':k,'Dağıtım Bedeli (TL/MWh)':v,'Dağıtım Bedeli (TL/kWh)':v/1000} for k,v in current['bedeller'].items()])
    if st.session_state.get('theme_mode') == 'dark':
        show_table(df)
        tariff_group=st.selectbox('Bedeli Düzenlenecek Abone Grubu',list(current['bedeller']),key='dark_tariff_group')
        price=st.number_input('Dağıtım Bedeli (TL/MWh)',min_value=0.0,value=float(current['bedeller'][tariff_group]),key='dark_price_'+selected+'_'+tariff_group)
        if st.button('Dönem Bedellerini Kaydet'):
            if tariff_group == 'İletim' and price != 0: st.error('İletim bedeli sıfır olmalıdır.')
            else: current['bedeller'][tariff_group]=price; yaz('dagitim_tarifeleri.json',periods); st.success('Tarife kaydedildi.')
    else:
        table=st.data_editor(df,disabled=['Abone Grubu','Dağıtım Bedeli (TL/kWh)'],hide_index=True,key='tariff_'+selected)
        if st.button('Dönem Bedellerini Kaydet'):
            vals=dict(zip(table['Abone Grubu'],table['Dağıtım Bedeli (TL/MWh)']))
            if any(pd.isna(v) or v<0 for v in vals.values()) or vals.get('İletim')!=0: st.error('Bedeller boş veya negatif olamaz; iletim bedeli sıfır olmalıdır.')
            else: current['bedeller']=vals; yaz('dagitim_tarifeleri.json',periods); st.success('Tarife kaydedildi.')
    yeni=st.date_input('Yeni Dönem Başlangıcı',value=date.today(),key='new_tariff')
    if st.button('Seçili Tarifeden Yeni Dönem Oluştur'):
        if yeni.isoformat() in [p['baslangic'] for p in periods]: st.error('Bu tarih zaten kayıtlı.')
        else: periods.append({'baslangic':yeni.isoformat(),'bedeller':current['bedeller'].copy()}); yaz('dagitim_tarifeleri.json',periods); st.rerun()
    if st.button('Seçili Dönemi Sil'):
        if len(periods)<2: st.error('Son dönem silinemez.')
        else: yaz('dagitim_tarifeleri.json',[p for p in periods if p['baslangic']!=selected]); st.rerun()
    with st.expander('Yedekleme ve Veri Dışa Aktarım'):
        download('abone_gruplari.json',gruplar,'Abone Grubu Yedeğini İndir')
        download('dagitim_tarifeleri.json',periods,'Tarife Yedeğini İndir')
