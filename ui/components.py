"""Kurumsal arayüz bileşenleri."""
import streamlit as st
import plotly.graph_objects as go
from config.theme import theme_css, LOGO
from config.settings import APP_VERSION
from core.formatting import parse_tr_number, format_tr_number
import pandas as pd
from services.epias_client import credentials

def tr(value, digits=2):
    return f'{value:,.{digits}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

def percent_tr(value: float) -> str:
    """Yüzde işaretini negatif işaretinden sonra gösterir."""
    return ('-' if value < 0 else '') + '%' + tr(abs(value))


def status():
    user, password = credentials()
    if st.session_state.get('epias_verified'):
        text, color = 'Piyasa Verisi: Çevrimiçi', '#34D399' if st.session_state.get('theme_mode') == 'dark' else '#059669'
    elif user and password:
        text, color = 'Piyasa Verisi: Hazır', '#FFD166' if st.session_state.get('theme_mode') == 'dark' else '#9A3412'
    else:
        text, color = 'Piyasa Verisi: Bağlı Değil', '#CBD5E1' if st.session_state.get('theme_mode') == 'dark' else '#475569'
    st.session_state['status_slot'].markdown(f'<span style="color:{color};font-weight:600">● {text}</span>', unsafe_allow_html=True)

def header():
    st.session_state.setdefault('theme_mode', 'light')
    def switch_theme():
        st.session_state['theme_mode'] = 'dark' if st.session_state['theme_toggle'] else 'light'
    left, middle, right = st.columns([5, 2, 2])
    with right:
        st.toggle('Karanlık Mod', value=st.session_state['theme_mode'] == 'dark', key='theme_toggle', on_change=switch_theme)
    st.markdown(theme_css(st.session_state['theme_mode']), unsafe_allow_html=True)
    with left:
        st.markdown(f'<div class="bee-header" style="display:flex;align-items:center;gap:15px">{LOGO}<div><h2 style="margin:0">Beefull <span class="bee-version">{APP_VERSION}</span></h2><span>Fatura ve Komisyon CRM</span></div></div>', unsafe_allow_html=True)
    with middle:
        st.session_state['status_slot'] = st.empty()
        status()


def tr_number_input(label, key, decimals=2):
    """Alan değiştiğinde Türkçe sayı biçimini uygular ve hatayı alan altında gösterir."""
    st.session_state.setdefault(key, format_tr_number(0, decimals))
    def normalize():
        try:
            st.session_state[key] = format_tr_number(parse_tr_number(st.session_state[key]), decimals)
            st.session_state.pop(key + '_error', None)
        except ValueError as exc:
            st.session_state[key + '_error'] = str(exc)
    raw = st.text_input(label, key=key, on_change=normalize)
    try:
        return parse_tr_number(raw)
    except ValueError as exc:
        st.error(st.session_state.get(key + '_error', str(exc)))
        return None


def show_table(rows):
    """Kaçışlanmış, temayla uyumlu ve yatay kaydırılabilir tablo."""
    frame = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    st.markdown('<div class="crm-table-wrap">' + frame.to_html(index=False, escape=True, classes='crm-table', border=0) + '</div>', unsafe_allow_html=True)


def figures(r, tuketim=1, theme_mode="light"):
    labels=['PTF','YEKDEM','Dağıtım','Baz BTV','Baz KDV','Komisyon KDV','Komisyon BTV','Net Komisyon','Net Enerji','Enerji Dışı','Brüt Fatura']
    vals=[r['E20'],r['E21'],r['E22'],r['E23'],r['E24'],r['E27'],r['E28'],r['E29'],0,r['E17'],0]
    fig=go.Figure(go.Waterfall(x=labels,y=vals,measure=['relative']*8+['total','relative','total'],increasing={'marker':{'color':'#F5B700'}},decreasing={'marker':{'color':'#059669'}},totals={'marker':{'color':'#42639C'}}))
    fig.update_layout(title='Birim Fiyat Kırılımı (TL/kWh)',template='plotly_white',separators=',.',margin=dict(l=10,r=10,t=55,b=15))
    names=['PTF','YEKDEM','Dağıtım','Vergiler','Net Komisyon','Enerji Dışı']
    values=[r['E20'],r['E21'],r['E22'],r['E23']+r['E24']+r['E27']+r['E28'],r['E29'],r['E17']]
    positive=[(name,value*tuketim) for name,value in zip(names,values) if value>0]
    pie=go.Figure(go.Pie(labels=[p[0] for p in positive],values=[p[1] for p in positive],hole=.58,marker=dict(colors=['#F5B700','#F97316','#42639C','#34D399','#FB7185','#9CA3AF'])))
    pie.update_layout(title='Fatura Maliyet Dağılımı (TL)',template='plotly_white',separators=',.',margin=dict(l=10,r=10,t=55,b=15))
    dark = theme_mode == 'dark'
    for chart in (fig, pie):
        chart.update_layout(paper_bgcolor='#13203A' if dark else '#FFFFFF', plot_bgcolor='#13203A' if dark else '#FFFFFF', font_color='#F1F5F9' if dark else '#0F1D3A', hoverlabel=dict(bgcolor='#304260' if dark else '#FFFFFF', font_color='#F1F5F9' if dark else '#0F1D3A'))
        chart.update_xaxes(gridcolor='#304260' if dark else '#E6DEC8')
        chart.update_yaxes(gridcolor='#304260' if dark else '#E6DEC8')
    return fig,pie

def grafikler(r, tuketim=1):
    left,right=st.columns(2)
    a,b=figures(r,tuketim,st.session_state.get("theme_mode", "light"))
    with left: st.plotly_chart(a,config={'displayModeBar':False},use_container_width=True)
    with right:
        st.plotly_chart(b,config={'displayModeBar':False},use_container_width=True)
        if r['E29']<0: st.info('Piyasa altı iskonto nedeniyle komisyon negatif.')


COST_LABELS={'E16':'Brüt Fatura Birim Fiyatı','E17':'Enerji Dışı Bedeller (KDV Dahil)','E18':'Net Enerji Birim Fiyatı','E20':'PTF','E21':'YEKDEM','E22':'Dağıtım Bedeli','E23':'BTV','E24':'KDV','E26':'Brüt Komisyon','E27':'Komisyon KDV','E28':'Komisyon BTV','E29':'Net Komisyon'}


def cost_table(r: dict, consumption: float, bill: float) -> None:
    """Fatura veya portföyün 13 kalemini gösterir."""
    rows=[{'Kalem':label,'Birim (TL/kWh)':tr(r[key],4),'Toplam (TL)':tr(r[key]*consumption),'Pay (%)':percent_tr(r[key]*consumption/bill*100)} for key,label in COST_LABELS.items()]
    rows.append({'Kalem':'Komisyon Oranı (%)','Birim (TL/kWh)':percent_tr(r['E30']*100),'Toplam (TL)':'—','Pay (%)':'—'})
    show_table(rows)


def donut_chart(r: dict, consumption: float, bill: float, theme_mode: str = 'light'):
    """Negatif komisyonu çıkartıp pozitif maliyet bileşenlerini gösterir."""
    _,fig=figures(r,consumption,theme_mode)
    fig.update_traces(textinfo='percent',hovertemplate='%{label}: %{value:,.2f} ₺<extra></extra>')
    fig.update_layout(height=510,legend=dict(orientation='h',y=-0.12),annotations=[dict(text=tr(bill)+' ₺',x=.5,y=.5,showarrow=False,font=dict(size=18))])
    return fig


def render_breakdown_and_chart(r: dict, consumption: float, bill: float, title: str = 'Maliyet Ayrıştırması', key: str = 'breakdown') -> None:
    """Aynı yükseklikte maliyet tablosu ve dağılım grafiği gösterir."""
    with st.container(key=key):
        left, right = st.columns([1.32, 1.0], gap='large', vertical_alignment='top')
        with left:
            with st.container(border=True):
                st.markdown(f'#### {title}')
                cost_table(r, consumption, bill)
        with right:
            with st.container(border=True):
                st.markdown('#### Fatura Maliyet Dağılımı')
                fig = donut_chart(r, consumption, bill, st.session_state.get('theme_mode', 'light'))
                fig.update_layout(title=None, height=450, margin=dict(l=10, r=10, t=10, b=30))
                st.plotly_chart(fig, config={'displayModeBar': False}, use_container_width=True)
                if r['E29'] < 0:
                    st.caption('Piyasa altı iskonto nedeniyle komisyon negatif.')
