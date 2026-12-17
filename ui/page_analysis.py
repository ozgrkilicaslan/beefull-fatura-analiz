"""Fatura analizi, kaynak kırılımları ve kıyaslama."""
from collections import Counter
from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st
from core.calculator import FaturaGirdisi, hesapla, tasarruf_simule_et
from core.formatting import format_tr_number
from config.settings import SHOW_SAMPLE_INVOICE_BUTTON
from services.data_store import oku, gunler, yekdem_ortalama, dagitim_ortalama
from services.epias_client import credentials, cached_ptf_detay, cached_yekdem, EpiasError
from exports.excel_exporter import export_excel, export_comparison_excel
from exports.pdf_exporter import export_pdf
from ui.components import tr, grafikler, status, tr_number_input, show_table
from ui.page_yekdem import selected_value
from ui.page_payments import payment_rows

def example():
    st.session_state.update({'ilk':date(2026,10,1),'son':date(2026,10,31),'tuketim':format_tr_number(405405.4054054054),'fatura':format_tr_number(3000000.),'guc':format_tr_number(200000.),'reaktif':format_tr_number(0.),'asim':format_tr_number(0.),'diger':format_tr_number(0.),'grup':'Mesken Tek Terim AG','manual_ptf':True,'manual_yek':True,'ptf':format_tr_number(2925.),'yek':format_tr_number(429.16)})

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
        with a: tuketim=tr_number_input('Tüketim (kWh)',key='tuketim')
        with b: fatura=tr_number_input('Fatura Toplamı (KDV Dahil, TL)',key='fatura')
        mods={'Otomatik (Gerçekleşen yoksa CK ve EPDK tahmininin en yükseği)':'otomatik','Tahminlerin En Yükseği (CK / EPDK)':'max','Gerçekleşen YEKDEM':'gerceklesen','CK Tahmini':'ck','EPDK Tahmini':'epdk'}
        mod=mods[st.selectbox('YEKDEM Kaynağı',list(mods))]
        auto=st.checkbox('Gerçekleşen YEKDEM Verisini Kontrol Et')
        periods_preview=sorted(oku('dagitim_tarifeleri.json'),key=lambda p:p['baslangic'])
        eligible=[p['baslangic'] for p in periods_preview if p['baslangic']<=ilk.isoformat()]
        tariff=eligible[-1] if eligible else periods_preview[0]['baslangic']
        days_preview=max(0,(son-ilk).days+1)
        unit_preview=(fatura/tuketim) if fatura is not None and tuketim is not None and tuketim>0 else None
        st.markdown(f'<div class="bee-preview">{days_preview} gün · BTV %{tr(selected["btv"]*100,1)} · KDV %{tr(selected["kdv"]*100,1)} · Tarife {tariff} · Brüt birim fiyat: '+(tr(unit_preview,2)+' TL/kWh' if unit_preview is not None else '—')+'</div>',unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('#### Enerji Dışı Fatura Bedelleri (KDV Hariç, TL)')
        a,b,c,d=st.columns(4)
        with a: guc=tr_number_input('Güç',key='guc')
        with b: reaktif=tr_number_input('Reaktif',key='reaktif')
        with c: asim=tr_number_input('Güç Aşım',key='asim')
        with d: diger=tr_number_input('Diğer',key='diger')
        if diger is not None and diger<0: st.warning('Negatif diğer bedel indirim veya iade olarak hesaplanır.')
    with st.expander('Müşteri ve Tesis Bilgileri (Opsiyonel)'):
        a,b,c,d=st.columns(4)
        with a: musteri=st.text_input('Müşteri Adı')
        with b: hesap=st.text_input('Hesap No')
        with c: tesisat=st.text_input('Tesisat No')
        with d: etso=st.text_input('ETSO Kodu')
    with st.expander('Özel PTF / YEKDEM Değeri ile Hesapla'):
        mp=st.checkbox('Özel PTF Kullan',key='manual_ptf'); ptf=tr_number_input('PTF (TL/MWh)',key='ptf')
        my=st.checkbox('Özel YEKDEM Kullan',key='manual_yek'); yek=tr_number_input('YEKDEM (TL/MWh)',key='yek')
    if st.button('Hesapla',type='primary'):
        st.session_state.pop('result',None)
        try:
            if any(v is None for v in (tuketim,fatura,guc,reaktif,asim,diger,ptf,yek)): raise ValueError('Lütfen sayısal alanlardaki hataları düzeltin.')
            if son<ilk: raise ValueError('Son okuma ilk okumadan önce olamaz.')
            user,pw=credentials(); data=oku('yekdem.json')
            if auto:
                for month,val in cached_yekdem(ilk,son,user,pw).items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['gerceklesen']=val
            hours=None
            saatlik=[]
            if not mp:
                st.session_state['epias_verified']=False; status()
                ptf,warning,saatlik=cached_ptf_detay(ilk,son,user,pw)
                hours=len(saatlik)
                st.session_state['epias_verified']=True; status()
                if warning: st.warning(warning)
            if not my: yek=yekdem_ortalama(ilk,son,data,mod)
            periods=oku('dagitim_tarifeleri.json'); dist,old=dagitim_ortalama(ilk,son,periods,grup)
            if old: st.warning('İlk kayıt öncesi günlerde en eski tarife kullanıldı.')
            g=FaturaGirdisi(tuketim,fatura,ptf,yek,dist,selected['btv'],selected['kdv'],guc,reaktif,asim,diger); result=hesapla(g)
            meta={'musteri':musteri,'hesap':hesap,'tesisat':tesisat,'etso':etso,'ilk':ilk.isoformat(),'son':son.isoformat(),'grup':grup, 'yekdem_modu':mod}
            days=list(gunler(ilk,son)); months=Counter(day.strftime('%Y-%m') for day in days); total=len(days)
            yrows=[]
            for month,count in months.items():
                val,src=(yek,'Özel Değer') if my else selected_value(data[month],mod)
                yrows.append({'Dönem':month,'Gün Sayısı':count,'Ağırlık (%)':count/total*100,'YEKDEM (TL/MWh)':val,'Kaynak':src, 'Gerçekleşen':data.get(month,{}).get('gerceklesen'), 'EPDK':data.get(month,{}).get('epdk'), 'CK':data.get(month,{}).get('ck')})
            ordered=sorted(periods,key=lambda p:p['baslangic']); counts=Counter()
            for day in days:
                eligible=[p for p in ordered if p['baslangic']<=day.isoformat()]; period=eligible[-1] if eligible else ordered[0]
                counts[(period['baslangic'],period['bedeller'][grup],not bool(eligible))]+=1
            drows=[{'Tarife Başlangıç':start,'Dönem Açıklaması':'En eski tarife uygulandı' if before else 'Geçerli tarife','Gün Sayısı':count,'Ağırlık (%)':count/total*100,'Dağıtım (TL/MWh)':val} for (start,val,before),count in counts.items()]
            pays=[p for p in oku('tedarik_odemeleri.json')['kayitlar'] if p['ay'] in months]
            details=[('YEKDEM',x['Dönem'],x['Gün Sayısı'],x['YEKDEM (TL/MWh)']) for x in yrows]+[('Dağıtım',x['Tarife Başlangıç'],x['Gün Sayısı'],x['Dağıtım (TL/MWh)']) for x in drows]
            for p in payment_rows(pays):
                details.extend((label,p['Tüketim Ayı'],None,p[label]) for label in ('YEKDEM Ödeme Tarihi','Dağıtım Ödeme Tarihi','BTV Ödeme Tarihi','Kalan Bakiye Tarihi'))
            st.session_state['result']=(g,result,meta,details,pays,yrows,drows,hours,mp,saatlik)
        except (ValueError,KeyError,EpiasError) as e: st.error(str(e))
    if 'result' in st.session_state:
        g,r,meta,details,pays,yrows,drows,hours,manual,saatlik=st.session_state['result']
        rate = r['E30'] * 100
        badge = 'Piyasa Altı / Avantajlı Tedarik' if rate < 0 else ('Rekabetçi Komisyon Seviyesi' if rate <= 4 else ('Orta Seviye Komisyon — İyileştirme Alanı' if rate <= 8 else 'Yüksek Komisyon — Güçlü Tasarruf Fırsatı'))
        st.info(badge)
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
        with b: st.download_button('Excel Raporu İndir',export_excel(g,meta,details, ptf_saatleri=saatlik, yekdem_rows=yrows, dagitim_rows=drows, payments=payment_rows(pays), hedef_orani=st.session_state.get("hedef_komisyon",3.0)/100),file_name='beefull_analiz.xlsx')
        with c: st.download_button('PDF Özeti İndir',export_pdf(g,r,meta),file_name='beefull_analiz.pdf')
        with st.container(border=True):
            st.markdown('#### Beefull Tasarruf Simülatörü')
            hedef=st.slider('Beefull Hedef Komisyon Oranı (%)',0.0,100.0,3.0,0.1,key='hedef_komisyon')
            sim=tasarruf_simule_et(g,hedef/100)
            x1,x2,x3,x4=st.columns(4)
            x1.metric('Birim Tasarruf',tr(sim['birim_tasarruf'],4)+' ₺/kWh')
            x2.metric('Dönemlik Net Tasarruf',tr(sim['net_tasarruf'])+' ₺')
            x3.metric('Fatura Düşüşü (Vergiler Dahil)',tr(sim['fatura_dususu'])+' ₺', '%'+tr(sim['fatura_dususu_orani']*100))
            x4.metric('Tahmini Yıllık Tasarruf',tr(sim['yillik_tasarruf'])+' ₺')
            st.caption('Aynı tüketim profiliyle tahmini 12 aylık fatura düşüşü.')
        with st.expander('Özet Metni Kopyala'):
            st.code(f"Beefull Fatura Analizi\nDönem: {meta['ilk']} – {meta['son']}\nKomisyon oranı: %{tr(r['E30']*100)}\nNet komisyon: {tr(r['toplam_komisyon'])} TL\nTahmini dönemlik fatura düşüşü: {tr(sim['fatura_dususu'])} TL",language=None)
        grafikler(r,g.tuketim)
        labels={'E16':'Brüt Fatura','E17':'Enerji Dışı Bedeller (KDV Dahil)','E18':'Net Enerji','E20':'PTF','E21':'YEKDEM','E22':'Dağıtım','E23':'BTV','E24':'KDV','E26':'Brüt Komisyon / Kalan Marj','E27':'Komisyon KDV','E28':'Komisyon BTV','E29':'Net Komisyon'}
        st.markdown('#### Maliyet Ayrıştırması')
        show_table([{'Kalem':v,'Birim Fiyat':tr(r[k],4)+' ₺/kWh','Toplam Tutar':tr(r[k]*g.tuketim)+' ₺','Fatura Payı':'%'+tr(r[k]*g.tuketim/g.fatura*100)} for k,v in labels.items()])
        with st.expander('Ağırlıklar ve Ödeme Takvimi'):
            st.markdown('**Aylık YEKDEM Ağırlık Kırılımı**'); show_table(yrows)
            st.markdown('**Tarih Bazlı Dağıtım Bedeli Kırılımı**'); show_table(drows)
            st.markdown('**İlgili Tedarik Ödeme Tarihleri (Bilgilendirme)**'); show_table(payment_rows(pays))
    if 'result' not in st.session_state:
        st.markdown('<div class="bee-empty">🐝 Fatura bilgilerini girip Hesapla’ya bastığınızda maliyet kırılımı, komisyon analizi ve tasarruf simülasyonu burada oluşur.</div>',unsafe_allow_html=True)
    if st.session_state['history']:
        rows=st.session_state['history']; st.subheader('Oturum Kıyaslama Geçmişi'); show_table(rows)
        if len(rows)>1:
            comparison=px.bar(rows,x='Dönem',y='Komisyon %',color='Müşteri',title='Komisyon Oranı Kıyaslaması')
            dark=st.session_state.get('theme_mode')=='dark'
            comparison.update_layout(paper_bgcolor='#13203A' if dark else '#FFFFFF',plot_bgcolor='#13203A' if dark else '#FFFFFF',font_color='#F1F5F9' if dark else '#0F1D3A',hoverlabel=dict(bgcolor='#304260' if dark else '#FFFFFF',font_color='#F1F5F9' if dark else '#0F1D3A'))
            comparison.update_xaxes(gridcolor='#304260' if dark else '#E6DEC8'); comparison.update_yaxes(gridcolor='#304260' if dark else '#E6DEC8')
            st.plotly_chart(comparison,config={'displayModeBar':False},use_container_width=True)
        st.download_button('Kıyaslama Raporunu İndir',export_comparison_excel(rows),file_name='beefull_kiyaslama.xlsx')

    elif 'result' in st.session_state:
        st.markdown('<div class="bee-empty">🐝 Kıyaslama listesi henüz boş. Bu analizi ekleyerek başlayabilirsiniz.</div>', unsafe_allow_html=True)
