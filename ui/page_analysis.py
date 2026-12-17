"""Tekil ve toplu fatura analizi yönlendirmesi."""
from collections import Counter
from datetime import date
import streamlit as st
from core.calculator import FaturaGirdisi, hesapla, tasarruf_simule_et
from core.formatting import format_tr_number
from config.settings import SHOW_SAMPLE_INVOICE_BUTTON, SHOW_SAVINGS_SIMULATOR, SHOW_WATERFALL_CHART
from services.data_store import oku, gunler, yekdem_ortalama, dagitim_ortalama
from services.epias_client import credentials, cached_ptf_detay, cached_yekdem, EpiasError
from exports.excel_exporter import export_excel
from exports.pdf_exporter import export_pdf
from ui.components import tr, status, tr_number_input, show_table, cost_table, donut_chart, percent_tr
from ui.page_yekdem import selected_value

def example():
    st.session_state.update({'ilk':date(2026,10,1),'son':date(2026,10,31),'tuketim':format_tr_number(405405.4054054054),'fatura':format_tr_number(3000000.),'guc':format_tr_number(200000.),'reaktif':format_tr_number(0.),'asim':format_tr_number(0.),'diger':format_tr_number(0.),'grup':'Mesken Tek Terim AG','manual_ptf':True,'manual_yek':True,'ptf':format_tr_number(2925.),'yek':format_tr_number(429.16)})

def render():
    mode=st.radio('Analiz Türü',['Tekil Fatura Analizi','Toplu Fatura Analizi (Excel)'],horizontal=True)
    if mode=='Toplu Fatura Analizi (Excel)':
        from ui.page_bulk_analysis import render as render_bulk
        render_bulk();return
    st.subheader('Fatura Analizi')
    if SHOW_SAMPLE_INVOICE_BUTTON: st.button('Örnek Fatura ile Dene',on_click=example)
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
        mods={'Otomatik (Gerçekleşen yoksa tahminlerin en yükseği)':'otomatik','Gerçekleşen YEKDEM (EPİAŞ)':'gerceklesen','EPDK Tahmini':'epdk','CK Senaryo 1':'ck_senaryo_1','CK Senaryo 2':'ck_senaryo_2','Tahminlerin En Yükseği (EPDK / CK Senaryo 1 / CK Senaryo 2)':'max'}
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
                yrows.append({'Dönem':month,'Gün Sayısı':count,'Ağırlık (%)':count/total*100,'YEKDEM (TL/MWh)':val,'Kaynak':src, 'Gerçekleşen':data.get(month,{}).get('gerceklesen'), 'EPDK':data.get(month,{}).get('epdk'), 'CK Senaryo 1':data.get(month,{}).get('ck_senaryo_1'),'CK Senaryo 2':data.get(month,{}).get('ck_senaryo_2')})
            ordered=sorted(periods,key=lambda p:p['baslangic']); counts=Counter()
            for day in days:
                eligible=[p for p in ordered if p['baslangic']<=day.isoformat()]; period=eligible[-1] if eligible else ordered[0]
                counts[(period['baslangic'],period['bedeller'][grup],not bool(eligible))]+=1
            drows=[{'Tarife Başlangıç':start,'Dönem Açıklaması':'En eski tarife uygulandı' if before else 'Geçerli tarife','Gün Sayısı':count,'Ağırlık (%)':count/total*100,'Dağıtım (TL/MWh)':val} for (start,val,before),count in counts.items()]
            details=[]
            st.session_state['result']=(g,result,meta,details,yrows,drows,hours,mp,saatlik)
        except (ValueError,KeyError,EpiasError) as e: st.error(str(e))
    if 'result' in st.session_state:
        g,r,meta,details,yrows,drows,hours,manual,saatlik=st.session_state['result']
        if r['uyari']: st.warning(r['uyari'])
        with st.container(key='kpi_area'):
            a,b,c,d=st.columns(4)
            a.metric('Komisyon Oranı (%)',percent_tr(r['E30']*100));b.metric('Net Komisyon (TL/kWh)',tr(r['E29'],4));c.metric('Toplam Net Komisyon (TL)',tr(r['toplam_komisyon']));d.metric('Net Enerji Birim Fiyatı (TL/kWh)',tr(r['E18'],4))
        st.caption(f"PTF {tr(g.ptf)} TL/MWh · {'Özel değer' if manual else str(hours)+' saat'} | YEKDEM {tr(g.yekdem)} TL/MWh · {', '.join(sorted({x['Kaynak'] for x in yrows}))} | Dağıtım {tr(g.dagitim)} TL/MWh")
        a,b=st.columns(2)
        with a: st.download_button('Excel Raporu İndir (.xlsx)',export_excel(g,meta,details,ptf_saatleri=saatlik,yekdem_rows=yrows,dagitim_rows=drows),file_name='beefull_analiz.xlsx')
        with b: st.download_button('PDF Özeti İndir (.pdf)',export_pdf(g,r,meta),file_name='beefull_analiz.pdf')
        if SHOW_SAVINGS_SIMULATOR:
            hedef=st.slider('Hedef Komisyon Oranı (%)',0.0,100.0,3.0,0.1)
            st.metric('Tahmini Yıllık Tasarruf',tr(tasarruf_simule_et(g,hedef/100)['yillik_tasarruf']))
        if SHOW_WATERFALL_CHART:
            from ui.components import figures
            st.plotly_chart(figures(r,g.tuketim,st.session_state.get('theme_mode','light'))[0],config={'displayModeBar':False})
        left,right=st.columns([1.32,1.0],gap='large')
        with left: st.markdown('#### Maliyet Ayrıştırması');cost_table(r,g.tuketim,g.fatura)
        with right: st.plotly_chart(donut_chart(r,g.tuketim,g.fatura,st.session_state.get('theme_mode','light')),config={'displayModeBar':False},use_container_width=True)
    else:
        st.markdown('<div class="bee-empty">🐝 Fatura bilgilerini girip Hesapla’ya bastığınızda analiz burada oluşur.</div>',unsafe_allow_html=True)
