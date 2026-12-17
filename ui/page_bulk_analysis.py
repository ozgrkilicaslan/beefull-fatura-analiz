"""Toplu fatura analizi ekranı."""
import streamlit as st
from core.batch_processor import analiz_et,portfoy_ozet
from services.bulk_importer import import_bulk
from services.data_store import oku
from services.epias_client import cached_ptf_detay,credentials
from exports.bulk_template import export_template
from exports.excel_exporter import export_bulk_excel,export_excel
from exports.pdf_exporter import export_pdf
from ui.components import tr,tr_number_input,show_table,cost_table,donut_chart,COST_LABELS,percent_tr

MODES={'Otomatik (Gerçekleşen yoksa tahminlerin en yükseği)':'otomatik','Gerçekleşen YEKDEM (EPİAŞ)':'gerceklesen','EPDK Tahmini':'epdk','CK Senaryo 1':'ck_senaryo_1','CK Senaryo 2':'ck_senaryo_2','Tahminlerin En Yükseği (EPDK / CK Senaryo 1 / CK Senaryo 2)':'max'}


def render():
    st.subheader('Toplu Fatura Analizi')
    groups=oku('abone_gruplari.json');st.markdown('#### Adım 1: Taslak Excel’i İndir')
    st.download_button('Taslak Excel’i İndir',export_template(groups),file_name='Beefull_Toplu_Fatura_Taslak.xlsx')
    st.markdown('#### Adım 2: Doldurulmuş Excel’i Yükle ve Hesapla')
    upload=st.file_uploader('Fatura Dosyası (.xlsx)',type=['xlsx'],key='bulk_upload')
    mode=MODES[st.selectbox('YEKDEM Kaynağı',list(MODES),key='bulk_mode')]
    with st.expander('Özel PTF / YEKDEM Değeri ile Hesapla'):
        mp=st.checkbox('Özel PTF Kullan',key='bulk_mp');ptf=tr_number_input('Özel PTF (TL/MWh)',key='bulk_ptf')
        my=st.checkbox('Özel YEKDEM Kullan',key='bulk_my');yek=tr_number_input('Özel YEKDEM (TL/MWh)',key='bulk_yek')
    if st.button('Toplu Faturaları Hesapla',type='primary'):
        if not upload: st.error('Lütfen bir fatura dosyası yükleyin.')
        elif (mp and ptf is None) or (my and yek is None): st.error('Özel değerleri kontrol edin.')
        else:
            try:
                rows,errors=import_bulk(upload,groups);bar=st.progress(0.0);user,pw=credentials()
                def fetch(first,last): return cached_ptf_detay(first,last,user,pw)
                results,more=analiz_et(rows,groups,oku('dagitim_tarifeleri.json'),oku('yekdem.json'),mode,fetch,ptf if mp else None,yek if my else None,bar.progress)
                st.session_state['bulk_result']=(results,errors+more,len(rows)+len(errors))
            except Exception as exc: st.error('Dosya işlenemedi: '+str(exc))
    if 'bulk_result' not in st.session_state: return
    items,errors,total=st.session_state['bulk_result']
    if errors: st.markdown('#### Hatalı Satırlar');show_table(errors)
    if not items: st.warning('Hesaplanabilir fatura bulunamadı.');return
    for warning in sorted({x['warning'] for x in items if x['warning']}): st.warning(warning)
    if any(x['old_tariff'] for x in items): st.warning('Bazı okumalarda en eski tarife öncesi günlere kayıtlı ilk tarife uygulandı.')
    portfolio=portfoy_ozet(items);r=portfolio['result'];consumption=portfolio['tuketim'];bill=portfolio['fatura']
    with st.container(key='kpi_area'):
        a,b,c,d=st.columns(4)
        a.metric('Ağırlıklı Komisyon Oranı (%)',percent_tr(r['E30']*100));b.metric('Toplam Net Komisyon (TL)',tr(r['toplam_komisyon']),tr(r['E29'],4)+' TL/kWh');c.metric('Toplam Fatura ve Tüketim',tr(bill)+' TL',tr(consumption)+' kWh');d.metric('Analiz Edilen Fatura',f'{len(items)} / {total}',tr(r['E18'],4)+' TL/kWh')
    st.download_button('Toplu Analiz Excel Raporu İndir (.xlsx)',export_bulk_excel(items,errors),file_name='Beefull_Toplu_Fatura_Analizi.xlsx',type='primary')
    a,b=st.columns([1.32,1],gap='large')
    with a: st.markdown('#### Portföy Maliyet Ayrıştırması');cost_table(r,consumption,bill)
    with b: st.plotly_chart(donut_chart(r,consumption,bill,st.session_state.get('theme_mode','light')),config={'displayModeBar':False},use_container_width=True)
    query=st.text_input('Müşteri / Tesisat / ETSO Ara').casefold();groups_filter=st.multiselect('Abone Grubu Filtresi',sorted({x['input']['grup'] for x in items}))
    view=st.radio('Görünüm',['Özet Görünüm','Kalem Kalem Detay Görünümü'],horizontal=True)
    basis=st.radio('Değer Türü',['Birim (TL/kWh)','Toplam (TL)'],horizontal=True) if view!='Özet Görünüm' else None
    filtered=[x for x in items if (not groups_filter or x['input']['grup'] in groups_filter) and (not query or query in ' '.join(str(x['input'][k]) for k in ('musteri','tesisat','etso')).casefold())]
    table=[]
    for x in filtered:
        row=x['input'];g=x['g'];v=x['result']
        record={'Müşteri':row['musteri'],'Tesisat':row['tesisat'],'ETSO':row['etso'],'Dönem':str(row['ilk'])+' / '+str(row['son']),'Abone Grubu':row['grup'],'Tüketim (kWh)':tr(g.tuketim),'Fatura (TL)':tr(g.fatura),'Net Enerji':tr(v['E18'],4),'Net Komisyon (TL/kWh)':tr(v['E29'],4),'Toplam Net Komisyon (TL)':tr(v['toplam_komisyon']),'Komisyon Oranı (%)':percent_tr(v['E30']*100)}
        if basis:
            for key,label in COST_LABELS.items(): record[label]=tr(v[key]*(g.tuketim if basis=='Toplam (TL)' else 1),2 if basis=='Toplam (TL)' else 4)
        table.append(record)
    show_table(table)
    selected=st.selectbox('Detayını İncelemek İstediğiniz Faturayı Seçin',range(len(items)),format_func=lambda i:f"#{items[i]['input']['row']} — {items[i]['input']['musteri']} | %{tr(items[i]['result']['E30']*100)}")
    item=items[selected];row=item['input'];g=item['g'];result=item['result']
    a,b=st.columns([1.32,1],gap='large')
    with a: cost_table(result,g.tuketim,g.fatura)
    with b: st.plotly_chart(donut_chart(result,g.tuketim,g.fatura,st.session_state.get('theme_mode','light')),config={'displayModeBar':False},use_container_width=True)
    meta={**row,'ilk':row['ilk'].isoformat(),'son':row['son'].isoformat()}
    a,b=st.columns(2)
    with a: st.download_button('Seçili Fatura Excel Raporu',export_excel(g,meta,ptf_saatleri=item['hours']),file_name='fatura.xlsx')
    with b: st.download_button('Seçili Fatura PDF Özeti',export_pdf(g,result,meta),file_name='fatura.pdf')
