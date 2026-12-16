"""Tekil analiz ve oturum kıyaslaması."""
from datetime import date
from collections import Counter
import plotly.express as px
import streamlit as st
from core.calculator import FaturaGirdisi, hesapla
from services.data_store import oku, gunler, yekdem_ortalama, dagitim_ortalama
from services.epias_client import credentials, cached_ptf, cached_yekdem, EpiasError
from exports.excel_exporter import export_excel, export_comparison_excel
from exports.pdf_exporter import export_pdf
from ui.components import tr, grafikler

def example():
    st.session_state.update({'ilk':date(2026,10,1),'son':date(2026,10,31),'tuketim':405405.4054054054,'fatura':3000000.,'guc':200000.,'reaktif':0.,'asim':0.,'diger':0.,'grup':'Mesken Tek Terim AG','manual_ptf':True,'manual_yek':True,'ptf':2925.,'yek':429.16,'manual_dist':True,'dist':2420.})

def render():
    st.subheader('Fatura & Komisyon Analizi')
    st.button('Örnek Fatura Doldur (Bee.xlsx)',on_click=example)
    gruplar=oku('abone_gruplari.json'); names=[g['ad'] for g in gruplar]
    c1,c2=st.columns(2)
    with c1:
        musteri=st.text_input('Müşteri Adı'); hesap=st.text_input('Hesap No'); tesisat=st.text_input('Tesisat No'); etso=st.text_input('ETSO Kodu')
        ilk=st.date_input('İlk Okuma Tarihi',value=date(2026,10,1),key='ilk')
        son=st.date_input('Son Okuma Tarihi',value=date(2026,10,31),key='son')
        grup=st.selectbox('Abone Grubu',names,key='grup')
        tuketim=st.number_input('Tüketim (kWh)',min_value=0.,value=0.,format='%.6f',key='tuketim')
        fatura=st.number_input('Fatura Toplamı (KDV dahil - TL)',min_value=0.,value=0.,key='fatura')
    with c2:
        guc=st.number_input('Güç Bedeli (KDV hariç - TL)',min_value=0.,key='guc')
        reaktif=st.number_input('Reaktif Bedeli (KDV hariç - TL)',min_value=0.,key='reaktif')
        asim=st.number_input('Güç Aşım Bedeli (KDV hariç - TL)',min_value=0.,key='asim')
        diger=st.number_input('Diğer Bedel (KDV hariç - TL)',key='diger')
        if diger<0: st.warning('Negatif diğer bedel indirim veya iade olarak hesaplanır.')
        mods={'Otomatik (Gerçekleşen varsa EPİAŞ, yoksa Max[CK, EPDK])':'otomatik','Max (CK Tahmini / EPDK Tahmini)':'max','Sadece Gerçekleşen YEKDEM (EPİAŞ)':'gerceklesen','Sadece CK Tahmini YEKDEM':'ck','Sadece EPDK Tahmini YEKDEM':'epdk'}
        mod=mods[st.selectbox('YEKDEM Kaynağı',list(mods))]
        auto=st.checkbox('EPİAŞ gerçekleşen YEKDEM otomatik kontrolü')
    with st.expander('Gelişmiş: Manuel PTF / YEKDEM Girişi (Opsiyonel)',expanded=False):
        mp=st.checkbox('Manuel PTF kullan',key='manual_ptf'); ptf=st.number_input('PTF (TL/MWh)',min_value=0.,key='ptf')
        my=st.checkbox('Manuel YEKDEM kullan',key='manual_yek'); yek=st.number_input('YEKDEM (TL/MWh)',min_value=0.,key='yek')
        md=st.checkbox('Manuel dağıtım kullan (örnek doğrulaması)',key='manual_dist'); override=st.number_input('Dağıtım (TL/MWh)',min_value=0.,key='dist')
        st.caption('Bee örneğindeki 2.420 TL/MWh dağıtım, resmi Mesken AG bedelinden farklıdır.')
    if st.button('Hesapla',type='primary'):
        st.session_state.pop('result', None)
        try:
            if son<ilk: raise ValueError('Son okuma ilk okumadan önce olamaz.')
            user,pw=credentials(); data=oku('yekdem.json')
            if auto:
                for month,val in cached_yekdem(ilk,son,user,pw).items(): data.setdefault(month,{'gerceklesen':None,'epdk':None,'ck':None})['gerceklesen']=val
            if not mp:
                st.session_state['epias_verified'] = False
                ptf,warning,hours=cached_ptf(ilk,son,user,pw)
                st.session_state['epias_verified'] = True
                if warning: st.warning(warning)
            if not my: yek=yekdem_ortalama(ilk,son,data,mod)
            periods=oku('dagitim_tarifeleri.json'); dist,old=dagitim_ortalama(ilk,son,periods,grup)
            if md: dist=override
            if old: st.warning('İlk kayıt öncesi günler için en eski tarife kullanıldı; geçmiş tarife ekleyebilirsiniz.')
            selected=next(g for g in gruplar if g['ad']==grup)
            g=FaturaGirdisi(tuketim,fatura,ptf,yek,dist,selected['btv'],selected['kdv'],guc,reaktif,asim,diger)
            result=hesapla(g)
            meta={'musteri':musteri,'hesap':hesap,'tesisat':tesisat,'etso':etso,'ilk':ilk.isoformat(),'son':son.isoformat(),'grup':grup}
            months=Counter(d.strftime('%Y-%m') for d in gunler(ilk,son))
            pays=[p for p in oku('tedarik_odemeleri.json')['kayitlar'] if p['ay'] in months]
            details=[('YEKDEM',m,n,'Manuel' if my else yekdem_ortalama(date.fromisoformat(m+'-01'),date.fromisoformat(m+'-01'),data,mod)) for m,n in months.items()]
            dcounts=Counter()
            ordered=sorted(periods,key=lambda p:p['baslangic'])
            for day in gunler(ilk,son):
                available=[p for p in ordered if p['baslangic']<=day.isoformat()]
                period=available[-1] if available else ordered[0]
                dcounts[(period['baslangic'],override if md else period['bedeller'][grup])]+=1
            details.extend(('Dağıtım (manuel)' if md else 'Dağıtım',p,n,value) for (p,value),n in dcounts.items())
            for p in pays: details.append(('Ödeme',p['ay'],None,str(p)))
            st.session_state['result']=(g,result,meta,details,pays)
        except (ValueError,KeyError,EpiasError) as e: st.error(str(e))
    if 'result' in st.session_state:
        g,r,meta,details,pays=st.session_state['result']
        if r['piyasa_alti_tedarik']: st.success('Piyasa Altı / Avantajlı Tedarik Tespit Edildi (ulusal tarife, eski sabit fiyat veya iskonto olabilir)')
        if r['uyari']: st.warning(r['uyari'])
        a,b,c,d=st.columns(4)
        a.metric('Komisyon Oranı','%'+tr(r['E30']*100)); b.metric('Net Komisyon',tr(r['E29'],4)+' ₺/kWh'); c.metric('Toplam Net Komisyon',tr(r['toplam_komisyon'])+' ₺'); d.metric('Net Enerji Birim Fiyatı',tr(r['E18'],4)+' ₺/kWh')
        grafikler(r)
        labels={'E16':'Brüt Fatura','E17':'Enerji Dışı Bedeller (KDV Dahil)','E18':'Net Enerji','E20':'PTF','E21':'YEKDEM','E22':'Dağıtım','E23':'BTV','E24':'KDV','E26':'Brüt Komisyon / Kalan Marj (Vergiler Dahil)','E27':'Komisyon KDV','E28':'Komisyon BTV','E29':'Net Komisyon'}
        st.dataframe([{'Kalem':v,'TL/kWh':r[k],'Toplam TL':r[k]*g.tuketim,'Fatura Payı %':r[k]*g.tuketim/g.fatura*100} for k,v in labels.items()],hide_index=True)
        with st.expander('Ağırlıklı YEKDEM / Dağıtım Kırılımı & Tedarik Ödeme Tarihleri'):
            st.write('YEKDEM ve ödeme kayıtları',details); st.write('Dağıtım ortalaması (TL/MWh)',g.dagitim); st.dataframe(pays)
        st.download_button('Excel Raporu İndir',export_excel(g,meta,details),file_name='beefull_analiz.xlsx')
        st.download_button('PDF Raporu İndir',export_pdf(g,r,meta),file_name='beefull_analiz.pdf')
        if st.button('Kıyaslama Geçmişine Kaydet'):
            st.session_state['history'].append({'Müşteri':meta['musteri'],'Hesap No':meta['hesap'],'Tesisat No':meta['tesisat'],'Dönem':meta['ilk']+' / '+meta['son'],'Komisyon %':r['E30']*100,'Net Komisyon TL':r['toplam_komisyon']})
    if st.session_state['history']:
        rows=st.session_state['history']; st.subheader('Oturum Kıyaslama Geçmişi'); st.dataframe(rows,hide_index=True)
        st.plotly_chart(px.bar(rows,x='Dönem',y='Komisyon %',color='Müşteri',title='Komisyon Oranı Kıyaslaması'),use_container_width=True)
        st.download_button('Kıyaslama Excel İndir',export_comparison_excel(rows),file_name='beefull_kiyaslama.xlsx')
