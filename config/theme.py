"""Beefull CRM tema belirteçleri ve Streamlit stilleri."""
LIGHT_TOKENS = {'bg-page':'#F5F2EB','bg-card':'#FFFFFF','bg-input':'#FFFFFF','bg-surface-alt':'#FFFBEB','border-color':'#E7DFCF','text-primary':'#1C1917','text-secondary':'#57534E','brand-yellow':'#F5B700','brand-orange':'#EA580C','shadow-card':'0 4px 16px rgba(65,45,15,.07)','kpi':'linear-gradient(135deg,#FFF7DB,#FFEDD5)','kpi-text':'#9A3412'}
DARK_TOKENS = {'bg-page':'#0E1015','bg-card':'#171B24','bg-input':'#1D222D','bg-surface-alt':'#231D12','border-color':'#2A2F3D','text-primary':'#F3F4F6','text-secondary':'#A1A1AA','brand-yellow':'#F5B700','brand-orange':'#FB923C','shadow-card':'0 4px 16px rgba(0,0,0,.2)','kpi':'linear-gradient(135deg,#2A2111,#2C1A10)','kpi-text':'#FCD34D'}
LOGO = '<svg width="44" height="44" viewBox="0 0 44 44" xmlns="http://www.w3.org/2000/svg"><path fill="#F5B700" d="M22 1 40 11v22L22 43 4 33V11z"/><path fill="#111827" d="M24 6 13 24h8l-2 14 12-20h-8z"/></svg>'


def theme_css(mode: str = 'light') -> str:
    """Oturum temasına uygun CSS üretir."""
    tokens = DARK_TOKENS if mode == 'dark' else LIGHT_TOKENS
    variables = ';'.join(f'--{key}:{value}' for key, value in tokens.items())
    return f"""<style>
    :root, .stApp {{ {variables}; color-scheme: {'dark' if mode == 'dark' else 'light'}; }}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"], [data-testid="stSidebar"] {{background:var(--bg-page)!important;color:var(--text-primary)!important}}
    .stApp {{font-family:Inter,'Plus Jakarta Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums}}
    h1,h2,h3,h4,p,label, [data-testid="stMarkdownContainer"] {{color:var(--text-primary)}}
    [data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] > div, [data-testid="stExpander"] {{background:var(--bg-card)!important;border:1px solid var(--border-color)!important;border-radius:12px;box-shadow:var(--shadow-card)}}
    [data-testid="stMetric"] {{padding:16px}}
    .st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetric"] {{background:var(--kpi)!important;border-left:5px solid var(--brand-orange)!important}}
    .st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetricValue"] {{color:var(--kpi-text)!important}}
    input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stFileUploaderDropzone"], [data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"], [role="option"], [data-baseweb="calendar"], [data-baseweb="datepicker"] {{background:var(--bg-input)!important;color:var(--text-primary)!important;border-color:var(--border-color)!important}}
    [role="option"]:hover {{background:var(--bg-surface-alt)!important}}
    [data-baseweb="tab-list"] {{background:var(--bg-page);gap:8px}}
    [data-baseweb="tab"] {{color:var(--text-secondary)!important}}
    [aria-selected="true"][data-baseweb="tab"] {{color:var(--brand-orange)!important}}
    button {{border-color:var(--border-color)!important}}
    button[kind="primary"] {{background:#F5B700!important;color:#1C1917!important}}
    [data-testid="stAlert"] {{background:var(--bg-surface-alt)!important;color:var(--text-primary)!important}}
    .crm-table-wrap {{overflow-x:auto;border:1px solid var(--border-color);border-radius:10px;background:var(--bg-card)}}
    .crm-table {{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;color:var(--text-primary);font-size:.88rem}}
    .crm-table th,.crm-table td {{padding:9px 12px;border-bottom:1px solid var(--border-color);text-align:left;white-space:nowrap}}
    .crm-table th {{background:var(--bg-surface-alt);font-weight:700}}
    .crm-table tr:hover td {{background:var(--bg-surface-alt)}}
    @media(max-width:640px) {{.block-container {{padding-left:1rem!important;padding-right:1rem!important}}}}
    </style>"""

CSS = theme_css()
