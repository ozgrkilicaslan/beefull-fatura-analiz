"""Fatura analizi, kaynak kırılımları ve kıyaslama."""
from collections import Counter
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st
from core.calculator import FaturaGirdisi, hesapla
from services.data_store import oku, gunler, yekdem_ortalama, dagitim_ortalama
from services.epias_client import credentials, cached_ptf, cached_yekdem, EpiasError
from exports.excel_exporter import export_excel, export_comparison_excel
from exports.pdf_exporter import export_pdf
from ui.components import tr, grafikler, status
from ui.page_yekdem import selected_value
from ui.page_payments import payment_rows

def example():
    st.session_state.update({'ilk':date(2026,10,1),'son':date(2026,10,31),'tuketim':405405.4054054054,'fatura':3000000.,'guc':200000.,'reaktif':0.,'asim':0.,'diger':0.,'grup':'Mesken Tek Terim AG','manual_ptf':True,'manual_yek':True,'ptf':2925.,'yek':429.16})

def render():
    st.subheader('Fatura ve Komisyon Analizi')
    st.button('Örnek Fatura ile Dene',on_click=example)
    groups=oku('abone_gruplari.json'); names=[g['ad'] for g in groups]
    with st.container(border=True):
        st.markdown('#### Fatura Temel Bilgileri')
        a,b,c=st.columns(3)
        with a: ilk=st.date_input('İlk Okuma Tarihi',value=date(2026,10,1),key='ilk')
        with b: son=st.date_input('Son Okuma Tarihi',value=date(2026,10,31),key='son')
        with c: grup=st.selectbox('Abone Grubu',names,key='grup')
        selected=next(g for g in groups if g['ad']==grup)
        st.caption(f"BTV %{tr(selected['btv']*100,1)} · KDV %{tr(selected['kdv']*100,1)}")
        a,b=st.columns(2)
        with a: tuketim=st.number_input('Tüketim (kWh)',min_value=0.,value=0.,format='%.6f',key='tuketim')
        with b: fatura=st.number_input('Fatura Toplamı (KDV Dahil, TL)',min_value=0.,value=0.,key='fatura')
        mods={'Otomatik (Gerçekleşen yoksa CK ve EPDK tahmininin en yükseği)':'otomatik','Tahminlerin En Yükseği (CK / EPDK)':'max','Gerçekleşen YEKDEM':'gerceklesen','CK Tahmini':'ck','EPDK Tahmini':'epdk'}
        mod=mods[st.selectbox('YEKDEM Kaynağı',list(mods))]
        auto=st.checkbox('Gerçekleşen YEKDEM Verisini Kontrol Et')
    with st.container(border=True):
        st.markdown('#### Enerji Dışı Fatura Bedelleri (KDV Hariç, TL)')
        a,b,c,d=st.columns(4)
        with a: guc=st.number_input('Güç',min_value=0.,key='guc')
        with b: reaktif=st.number_input('Reaktif',min_value=0.,key='reaktif')
        with c: asim=st.number_input('Güç Aşım',min_value=0.,key='asim')
        with d: diger=st.number_input('Diğer',key='diger')
        if diger<0: st.warning('Negatif diğer bedel indirim veya iade olarak hesaplanır.')
    with st.expander('Müşteri ve Tesis Bilgileri (Opsiyonel)'):
        a,b,c,d=st.columns(4)
        with a: musteri=st.text_input('Müşteri Adı')
        with b: hesap=st.text_input('Hesap No')
        with c: tesisat=st.text_input('Tesisat No')
        with d: etso=st.text_input('ETSO Kodu')
    with st.expander('Özel PTF / YEKDEM Değeri ile Hesapla'):
        mp=st.checkbox('Özel PTF Kullan',key='manual_ptf'); ptf=st.number_input('PTF (TL/MWh)',min_value=0.,key='ptf')
        my=st.checkbox('Özel YEKDEM Kullan',key='manual_yek'); yek=st.number_input('YEKDEM (TL/MWh)',min_value=0.,key='yek')
    if st.button('Hesapla',type='primary'):
        st.session_state.pop('result',None)
        try:
            if son<ilk: raise ValueError('Son okuma ilk okumadan önce olamaz.')
            user,pw=credentials(); data=oku('yekdem.json')
            if auto:
                for month,val in cached_yekdem(ilk,son,user,pw).items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['gerceklesen']=val
            hours=None
            if not mp:
                st.session_state['epias_verified']=False; status()
                ptf,warning,hours=cached_ptf(ilk,son,user,pw)
                st.session_state['epias_verified']=True; status()
                if warning: st.warning(warning)
            if not my: yek=yekdem_ortalama(ilk,son,data,mod)
            periods=oku('dagitim_tarifeleri.json'); dist,old=dagitim_ortalama(ilk,son,periods,grup)
            if old: st.warning('İlk kayıt öncesi günlerde en eski tarife kullanıldı.')
            g=FaturaGirdisi(tuketim,fatura,ptf,yek,dist,selected['btv'],selected['kdv'],guc,reaktif,asim,diger); result=hesapla(g)
            meta={'musteri':musteri,'hesap':hesap,'tesisat':tesisat,'etso':etso,'ilk':ilk.isoformat(),'son':son.isoformat(),'grup':grup}
            days=list(gunler(ilk,son)); months=Counter(day.strftime('%Y-%m') for day in days); total=len(days)
            yrows=[]
            for month,count in months.items():
                val,src=(yek,'Özel Değer') if my else selected_value(data[month],mod)
                yrows.append({'Dönem':month,'Gün Sayısı':count,'Ağırlık (%)':count/total*100,'YEKDEM (TL/MWh)':val,'Kaynak':src})
            ordered=sorted(periods,key=lambda p:p['baslangic']); counts=Counter()
            for day in days:
                eligible=[p for p in ordered if p['baslangic']<=day.isoformat()]; period=eligible[-1] if eligible else ordered[0]
                counts[(period['baslangic'],period['bedeller'][grup],not bool(eligible))]+=1
            drows=[{'Tarife Başlangıç':start,'Dönem Açıklaması':'En eski tarife uygulandı' if before else 'Geçerli tarife','Gün Sayısı':count,'Ağırlık (%)':count/total*100,'Dağıtım (TL/MWh)':val} for (start,val,before),count in counts.items()]
            pays=[p for p in oku('tedarik_odemeleri.json')['kayitlar'] if p['ay'] in months]
            details=[('YEKDEM',x['Dönem'],x['Gün Sayısı'],x['YEKDEM (TL/MWh)']) for x in yrows]+[('Dağıtım',x['Tarife Başlangıç'],x['Gün Sayısı'],x['Dağıtım (TL/MWh)']) for x in drows]
            for p in payment_rows(pays):
                details.extend((label,p['Tüketim Ayı'],None,p[label]) for label in ('YEKDEM Ödeme Tarihi','Dağıtım Ödeme Tarihi','BTV Ödeme Tarihi','Kalan Bakiye Tarihi'))
            st.session_state['result']=(g,result,meta,details,pays,yrows,drows,hours,mp)
        except (ValueError,KeyError,EpiasError) as e: st.error(str(e))
    if 'result' in st.session_state:
        g,r,meta,details,pays,yrows,drows,hours,manual=st.session_state['result']
        if r['piyasa_alti_tedarik']: st.success('Piyasa altı / avantajlı tedarik tespit edildi.')
        if r['uyari']: st.warning(r['uyari'])
        with st.container(key='kpi_area'):
            a,b,c,d=st.columns(4)
            a.metric('Komisyon Oranı','%'+tr(r['E30']*100)); b.metric('Birim Net Komisyon',tr(r['E29'],4)+' ₺/kWh'); c.metric('Toplam Net Komisyon',tr(r['toplam_komisyon'])+' ₺'); d.metric('Net Enerji Birim Fiyatı',tr(r['E18'],4)+' ₺/kWh')
        st.info(f"PTF: {meta['ilk']} – {meta['son']} · {'Özel değer' if manual else str(hours)+' saat'} | YEKDEM: {', '.join(sorted({x['Kaynak'] for x in yrows}))} | Tarife: {', '.join(x['Tarife Başlangıç'] for x in drows)}")
        a,b,c=st.columns(3)
        with a:
            if st.button('Kıyaslamaya Ekle'):
                st.session_state['history'].append({'Müşteri':meta['musteri'],'Hesap No':meta['hesap'],'Tesisat No':meta['tesisat'],'Dönem':meta['ilk']+' / '+meta['son'],'Komisyon %':r['E30']*100,'Net Komisyon TL':r['toplam_komisyon']})
            st.caption('Oturum süresince saklanır.')
        with b: st.download_button('Excel Raporu İndir',export_excel(g,meta,details),file_name='beefull_analiz.xlsx')
        with c: st.download_button('PDF Özeti İndir',export_pdf(g,r,meta),file_name='beefull_analiz.pdf')
        grafikler(r,g.tuketim)
        labels={'E16':'Brüt Fatura','E17':'Enerji Dışı Bedeller (KDV Dahil)','E18':'Net Enerji','E20':'PTF','E21':'YEKDEM','E22':'Dağıtım','E23':'BTV','E24':'KDV','E26':'Brüt Komisyon / Kalan Marj','E27':'Komisyon KDV','E28':'Komisyon BTV','E29':'Net Komisyon'}
        st.markdown('#### Maliyet Ayrıştırması')
        st.dataframe([{'Kalem':v,'Birim Fiyat':tr(r[k],4)+' ₺/kWh','Toplam Tutar':tr(r[k]*g.tuketim)+' ₺','Fatura Payı':'%'+tr(r[k]*g.tuketim/g.fatura*100)} for k,v in labels.items()],hide_index=True,use_container_width=True)
        with st.expander('Ağırlıklar ve Ödeme Takvimi'):
            st.markdown('**Aylık YEKDEM Ağırlık Kırılımı**'); st.dataframe(yrows,hide_index=True)
            st.markdown('**Tarih Bazlı Dağıtım Bedeli Kırılımı**'); st.dataframe(drows,hide_index=True)
            st.markdown('**İlgili Tedarik Ödeme Tarihleri (Bilgilendirme)**'); st.dataframe(payment_rows(pays),hide_index=True)
    if st.session_state['history']:
        rows=st.session_state['history']; st.subheader('Oturum Kıyaslama Geçmişi'); st.dataframe(rows,hide_index=True)
        if len(rows)>1: st.plotly_chart(px.bar(rows,x='Dönem',y='Komisyon %',color='Müşteri',title='Komisyon Oranı Kıyaslaması'),config={'displayModeBar':False},use_container_width=True)
        st.download_button('Kıyaslama Raporunu İndir',export_comparison_excel(rows),file_name='beefull_kiyaslama.xlsx')
