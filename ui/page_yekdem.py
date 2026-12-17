"""Gerçekleşen ve tahmin YEKDEM kaynaklarının yönetimi."""
from datetime import date
import streamlit as st
from services.data_store import oku,yaz,yekdem_sec
from services.epdk_parsers import karar_oku,karar_birlestir
from services.ck_parser import ck_yekdem_oku
from services.epias_client import cached_yekdem,credentials,EpiasError
from ui.components import show_table
from core.formatting import parse_tr_number
from ui.page_tariffs import download


def selected_value(row, mode='otomatik'):
    return yekdem_sec(row,mode)


def render():
    st.subheader('YEKDEM Yönetimi');data=oku('yekdem.json')
    years=sorted({int(month[:4]) for month in data})
    year=st.selectbox('Güncellenecek Yıl',years,index=years.index(date.today().year) if date.today().year in years else 0)
    if st.button('EPİAŞ Verilerini Güncelle'):
        try:
            user,pw=credentials();values=cached_yekdem(date(year,1,1),date(year,12,31),user,pw)
            for month,val in values.items(): data.setdefault(month,{})['gerceklesen']=val
            if values: yaz('yekdem.json',data);st.success(f'{len(values)} ay güncellendi.')
            else: st.warning('Seçilen yıl için açıklanmış YEKDEM verisi bulunamadı.')
        except EpiasError: st.error('Piyasa verileri alınamadı.')
    with st.expander('EPDK Kurul Kararı Yükle (.docx)'):
        upload=st.file_uploader('EPDK Karar Dosyası',type=['docx'])
        if upload:
            try:
                decision=karar_oku(upload);st.caption(f"Karar {decision['karar_no']} · {decision['karar_tarihi']}")
                if st.button('Kurul Kararını Uygula'): karar_birlestir(data,decision);yaz('yekdem.json',data);st.rerun()
            except ValueError as exc: st.error(str(exc))
    with st.expander('CK Tahmin Dosyası Yükle (.xlsx)'):
        upload_ck=st.file_uploader('CK Tahmin Dosyası',type=['xlsx'])
        if upload_ck:
            try:
                scenarios=ck_yekdem_oku(upload_ck);st.caption('İki senaryo da okundu.')
                if st.button('CK Tahminlerini Uygula'):
                    for key,months in scenarios.items():
                        for month,value in months.items(): data.setdefault(month,{})[key]=value
                    yaz('yekdem.json',data);st.rerun()
            except ValueError as exc: st.error(str(exc))
    rows=[]
    for month,row in sorted(data.items()):
        value,source=selected_value(row)
        rows.append({'Dönem':month,'Gerçekleşen YEKDEM (TL/MWh)':row.get('gerceklesen'),'EPDK Tahmini (TL/MWh)':row.get('epdk'),'EPDK Karar Tarihi':row.get('epdk_karar_tarihi'),'CK Senaryo 1 (TL/MWh)':row.get('ck_senaryo_1'),'CK Senaryo 2 (TL/MWh)':row.get('ck_senaryo_2'),'Aktif Otomatik Değer':value,'Kullanılan Kaynak':source})
    show_table(rows)

    with st.expander('YEKDEM Değerlerini Düzenle'):
        month=st.selectbox('Düzenlenecek Dönem',sorted(data),key='yek_edit_month')
        edited={}
        for key,label in [('gerceklesen','Gerçekleşen YEKDEM'),('epdk','EPDK Tahmini'),('ck_senaryo_1','CK Senaryo 1'),('ck_senaryo_2','CK Senaryo 2')]:
            value=data[month].get(key)
            edited[key]=st.text_input(label,value='' if value is None else str(value).replace('.',','),key=f'yek_edit_{month}_{key}')
        if st.button('YEKDEM Değerlerini Kaydet'):
            try:
                values={key:(parse_tr_number(value) if value.strip() else None) for key,value in edited.items()}
                if any(value is not None and value<0 for value in values.values()): raise ValueError('YEKDEM negatif olamaz.')
                if values['epdk'] != data[month].get('epdk'):
                    data[month].pop('epdk_karar_tarihi',None);data[month].pop('epdk_karar_no',None)
                data[month].update(values);yaz('yekdem.json',data);st.success('Değerler kaydedildi.')
            except ValueError as exc: st.error(str(exc))
    with st.expander('Yeni Yıl ve Yedekleme'):
        new_year=st.number_input('Eklenecek Yıl',min_value=2000,max_value=2100,value=2028,step=1)
        if st.button('Yıl Ekle'):
            for m in range(1,13): data.setdefault(f'{new_year}-{m:02}',{'gerceklesen':None,'epdk':None,'ck_senaryo_1':None,'ck_senaryo_2':None})
            yaz('yekdem.json',data);st.rerun()
        download('yekdem.json',data,'YEKDEM Yedeğini İndir')
