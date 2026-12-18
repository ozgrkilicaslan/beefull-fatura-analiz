"""Beefull CRM tema belirteçleri ve Streamlit stilleri."""
LIGHT_TOKENS = {'bg-page':'#F4F1EA','bg-card':'#FFFFFF','bg-input':'#FFFFFF','bg-surface-alt':'#FFFBEB','border-color':'#E6DEC8','text-primary':'#0F1D3A','text-secondary':'#4B5B76','brand-yellow':'#F5B700','brand-orange':'#EA580C','shadow-card':'0 4px 16px rgba(65,45,15,.07)','kpi':'linear-gradient(135deg,#FFF8E1,#FFEDD5)','kpi-text':'#9A3412'}
DARK_TOKENS = {'bg-page':'#0A1122','bg-card':'#13203A','bg-input':'#192948','bg-surface-alt':'#21355C','border-color':'#304260','text-primary':'#F1F5F9','text-secondary':'#CBD5E1','brand-yellow':'#F5B700','brand-orange':'#F97316','shadow-card':'0 10px 30px rgba(4,9,20,.35)','kpi':'linear-gradient(135deg,#1A2847,#3A2A1A)','kpi-text':'#FFD166'}
LOGO = '<svg width="44" height="44" viewBox="0 0 44 44" xmlns="http://www.w3.org/2000/svg"><path fill="#F5B700" d="M22 1 40 11v22L22 43 4 33V11z"/><path fill="#111827" d="M24 6 13 24h8l-2 14 12-20h-8z"/></svg>'


def theme_css(mode: str = 'light') -> str:
    """Oturum temasına uygun CSS üretir."""
    tokens = DARK_TOKENS if mode == 'dark' else LIGHT_TOKENS
    variables = ';'.join(f'--{key}:{value}' for key, value in tokens.items())
    return f"""<style>
    :root, .stApp {{ {variables}; color-scheme: {'dark' if mode == 'dark' else 'light'}; }}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"], [data-testid="stSidebar"] {{background:var(--bg-page)!important;color:var(--text-primary)!important}}
    [data-testid="stAppViewContainer"] {{background:{'linear-gradient(180deg,#0A1122 0%,#0E172B 55%,#111C33 100%)' if mode == 'dark' else 'radial-gradient(circle at top,#fff8e7,#F4F1EA 45%)'}!important}}
    [data-testid="stMain"] {{background:transparent!important}}
    .stApp {{font-family:Inter,'Plus Jakarta Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums}}
    h1,h2,h3,h4,p,label, [data-testid="stMarkdownContainer"] {{color:var(--text-primary)}}
    [data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"] > div, [data-testid="stExpander"] {{background:var(--bg-card)!important;border:1px solid var(--border-color)!important;border-radius:12px;box-shadow:var(--shadow-card)}}
    [data-testid="stMetric"] {{padding:16px}}
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{color:var(--text-primary)!important}}
    .st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetric"] {{background:var(--kpi)!important;border-top:4px solid var(--brand-orange)!important}}
    .st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetricValue"], .st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetricValue"] * {{color:var(--kpi-text)!important}}
    input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stFileUploaderDropzone"], [data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"], [role="option"], [data-baseweb="calendar"], [data-baseweb="datepicker"] {{background:var(--bg-input)!important;color:var(--text-primary)!important;border-color:var(--border-color)!important}}
    [role="option"]:hover {{background:var(--bg-surface-alt)!important}}
    [data-baseweb="tab-list"] {{background:var(--bg-page);gap:8px}}
    [data-baseweb="tab"] {{color:var(--text-secondary)!important}}
    [aria-selected="true"][data-baseweb="tab"] {{color:var(--brand-orange)!important}}
    button {{border-color:var(--border-color)!important;transition:transform 180ms ease,box-shadow 180ms ease}}
    button:hover {{transform:translateY(-1px)}}
    [data-testid="stButton"] button:not([kind="primary"]), [data-testid="stDownloadButton"] button {{background:var(--bg-input)!important;color:var(--text-primary)!important}}
    [data-baseweb="calendar"] button, [data-baseweb="calendar"] div, [data-baseweb="calendar"] span {{color:var(--text-primary)}}
    [data-baseweb="popover"] {{background:var(--bg-input)!important}}
    [data-testid="stDateInputField"], [data-testid="stDateInputCalendar"] {{background:var(--bg-input)!important;color:var(--text-primary)!important;border:1px solid var(--border-color)!important}}
    [data-testid="stDateInputCalendar"] * {{color:var(--text-primary)!important}}
    [data-testid="stDateInputCalendar"] [aria-selected="true"], [data-testid="stDateInputCalendar"] [data-selected="true"] {{background:#F5B700!important;color:#0F1D3A!important}}
    [data-testid="stDateInputCalendar"] button:hover {{background:var(--bg-surface-alt)!important}}

    input:focus, [data-baseweb="select"]:focus-within {{outline:2px solid #F5B700;box-shadow:0 0 0 3px rgba(245,183,0,.18)}}
    .bee-header {{background:radial-gradient(circle at 85% 20%,rgba(245,183,0,.2),transparent 40%),linear-gradient(135deg,#0F1D3A,#172B52 72%,#2B2A28);border-bottom:3px solid #F5B700;border-radius:14px;padding:14px 18px;color:#F1F5F9}}
    .bee-header h2,.bee-header span {{color:#F1F5F9!important}}
    .bee-header .bee-version {{font-size:.72rem;font-weight:600;padding:3px 8px;border:1px solid #F5B700;border-radius:20px;vertical-align:middle;font-variant-numeric:tabular-nums}}
    [class*="st-key-breakdown"] [data-testid="stHorizontalBlock"] {{align-items:stretch!important}}
    [class*="st-key-breakdown"] [data-testid="stColumn"], [class*="st-key-breakdown"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"], [class*="st-key-breakdown"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] {{display:flex!important;flex-direction:column;align-self:stretch!important;flex-grow:1}}
    [class*="st-key-breakdown"] [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] {{flex:1}}
    .bee-preview,.bee-empty {{background:var(--bg-surface-alt);color:var(--text-primary);border:1px solid var(--border-color);border-radius:12px;padding:14px 16px;margin:12px 0}}

    button[kind="primary"], button[kind="primary"] p {{background:#F5B700!important;color:#0F1D3A!important}}
    [data-testid="stAlert"] {{background:var(--bg-surface-alt)!important;color:var(--text-primary)!important}}
    .crm-table-wrap {{overflow-x:auto;border:1px solid var(--border-color);border-radius:10px;background:var(--bg-card)}}
    .crm-table {{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;color:var(--text-primary);font-size:.88rem}}
    .crm-table th,.crm-table td {{padding:9px 12px;border-bottom:1px solid var(--border-color);text-align:left;white-space:nowrap}}
    .crm-table th {{background:var(--bg-surface-alt);font-weight:700}}
    .crm-table tr:hover td {{background:var(--bg-surface-alt)}}
    @media(max-width:640px) {{.block-container {{padding-left:1rem!important;padding-right:1rem!important}}}}
    </style>"""

CSS = theme_css()
