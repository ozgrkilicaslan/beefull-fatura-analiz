"""Beefull görsel kimliği."""
CSS = '''<style>
.stApp{background:#F8FAFC;color:#0F172A;font-family:Inter,'Plus Jakarta Sans',system-ui,sans-serif;font-variant-numeric:tabular-nums} h1,h2,h3{color:#111827}
[data-testid="stMetric"]{background:white;border:1px solid #E2E8F0;border-radius:12px;padding:16px}
button[kind="primary"]{background:#F5B700;color:#111827;border:0}
button[kind="primary"]:hover{background:#E0A600;color:#111827}
[data-testid="stMetricValue"], [data-testid="stDataFrame"]{font-variant-numeric:tabular-nums}
.st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetric"]{background:#111827;border-color:#111827;color:#F5B700}
.st-key-kpi_area [data-testid="stColumn"]:first-child [data-testid="stMetric"] label{color:#fff}
.st-key-fatura_giris{background:#fff;border:1px solid #C7D7E4!important;border-radius:16px!important;padding:1.1rem!important}
.st-key-fatura_giris [data-testid="stHorizontalBlock"]{gap:.45rem;align-items:center}
.st-key-fatura_giris [data-testid="stVerticalBlock"]{gap:.28rem}
.bee-input-label{background:#eaf1f6;color:#14243e;border-radius:8px;padding:.52rem .8rem;font-weight:650;line-height:1.25}
.st-key-fatura_giris input,.st-key-fatura_giris [data-baseweb="select"] > div{background:#fff;border-radius:8px}
.bee-section-label{color:#6b7280;font-size:.76rem;font-weight:700;letter-spacing:.06em;margin:.85rem 0 .35rem}
.bee-results{display:grid;gap:4px;margin:0 0 1.4rem}
.bee-result-row{display:flex;align-items:center;gap:.75rem;border-radius:10px;background:#edf0f3;color:#111827;min-height:42px;padding:.2rem .35rem .2rem .75rem}
.bee-result-row.highlight{background:#fff0ac}
.bee-result-icon{width:1.6rem;text-align:center;font-size:1.15rem;font-weight:700}
.bee-result-label{flex:1;font-weight:650}
.bee-result-value{font-weight:750;text-align:right;white-space:nowrap;padding:.48rem .85rem;border-radius:9px}
.bee-result-row.highlight .bee-result-value{background:#F5B700}
@media(max-width:640px){.bee-result-row{gap:.3rem;font-size:.86rem}.bee-result-value{padding:.4rem}.st-key-fatura_giris{padding:.65rem!important}}
</style>'''
LOGO = '''<svg width="44" height="44" viewBox="0 0 44 44" xmlns="http://www.w3.org/2000/svg"><path fill="#F5B700" d="M22 1 40 11v22L22 43 4 33V11z"/><path fill="#111827" d="M24 6 13 24h8l-2 14 12-20h-8z"/></svg>'''
