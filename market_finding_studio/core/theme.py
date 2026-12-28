"""Tema visual: palet oranye-kuning ala Indosat, tegas dan profesional."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

AMBER = "#F2A100"       # primer
AMBER_DARK = "#C97F00"
ORANGE = "#E4630C"      # aksen tegas
YELLOW = "#FFC933"
CHARCOAL = "#1F2328"
INK = "#2B2F36"
GRAY = "#6B7280"
LIGHT = "#F6F1E7"
LINE = "#E5DFD2"
RED = "#B42318"
GREEN = "#2F7D4F"

OP_COLORS = {
    "IOH": AMBER, "INDOSAT": AMBER, "HUTCHISON": ORANGE,
    "TELKOMSEL": "#B42318", "XL": "#2A5A8C", "SMARTFREN": "#7B4B94", "XLSF": "#2A5A8C",
}
CLUSTER_COLORS = [AMBER, CHARCOAL, ORANGE, "#2A5A8C", "#7B4B94", "#2F7D4F", "#8A6D3B", "#6B7280"]
SEQ = [[0, "#FFF3D6"], [0.5, "#F2A100"], [1, "#7A3E00"]]
DIV = [[0, "#2A5A8C"], [0.5, "#F6F1E7"], [1, "#B42318"]]


def register_plotly():
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=INK),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=CLUSTER_COLORS,
        xaxis=dict(gridcolor=LINE, linecolor="#B9B2A3", zeroline=False, showline=True, ticks="outside", tickcolor="#B9B2A3"),
        yaxis=dict(gridcolor=LINE, linecolor="#B9B2A3", zeroline=False, showline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=10, t=50, b=10),
        title=dict(font=dict(size=15, color=CHARCOAL), x=0.0, xanchor="left"),
        hoverlabel=dict(bgcolor="white", bordercolor=AMBER, font_size=12),
    )
    pio.templates["ioh"] = t
    pio.templates.default = "ioh"


CSS = f"""
<style>
.block-container {{padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1500px;}}
header[data-testid="stHeader"] {{background: transparent;}}
section[data-testid="stSidebar"] {{background: {CHARCOAL};}}
section[data-testid="stSidebar"] * {{color: #EDE7DA;}}
section[data-testid="stSidebar"] .stRadio label, section[data-testid="stSidebar"] label {{color:#EDE7DA !important;}}
section[data-testid="stSidebar"] input {{color:#1F2328 !important; -webkit-text-fill-color:#1F2328 !important; background:#FFFFFF !important;}}
section[data-testid="stSidebar"] hr {{border-color:#3A3F47;}}
section[data-testid="stSidebar"] [data-baseweb="select"] > div {{background:#2B2F36; border-color:#444A53;}}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {{background:#2B2F36; border:1px dashed #5A606A;}}
section[data-testid="stSidebar"] button {{background:#2B2F36; color:#FFC933; border:1px solid #5A606A;}}
.ioh-banner {{background:{CHARCOAL}; color:white; padding:18px 24px; border-radius:6px; border-left:8px solid {AMBER}; margin-bottom:18px;}}
.ioh-banner h1 {{font-size:1.55rem; margin:0; color:white; font-weight:700; letter-spacing:.2px;}}
.ioh-banner p {{margin:4px 0 0 0; color:#D9D2C3; font-size:.92rem;}}
.kpi {{background:white; border:1px solid {LINE}; border-top:4px solid {AMBER}; border-radius:4px; padding:12px 14px; height:100%;}}
.kpi .l {{font-size:.74rem; text-transform:uppercase; letter-spacing:.6px; color:{GRAY}; font-weight:600;}}
.kpi .v {{font-size:1.7rem; font-weight:700; color:{CHARCOAL}; line-height:1.25;}}
.kpi .d {{font-size:.82rem; color:{GRAY};}}
.kpi.bad {{border-top-color:{RED};}} .kpi.good {{border-top-color:{GREEN};}} .kpi.dark {{border-top-color:{CHARCOAL};}}
.kpi .d.bad {{color:{RED}; font-weight:600;}} .kpi .d.good {{color:{GREEN}; font-weight:600;}}
.sec {{border-bottom:2px solid {AMBER}; margin:26px 0 10px 0; padding-bottom:4px;}}
.sec h3 {{margin:0; font-size:1.1rem; color:{CHARCOAL}; font-weight:700;}}
.sec p {{margin:2px 0 0 0; color:{GRAY}; font-size:.86rem;}}
.note {{background:{LIGHT}; border-left:4px solid {AMBER}; padding:10px 14px; border-radius:3px; font-size:.9rem; margin:8px 0;}}
.note.warn {{border-left-color:{ORANGE}; background:#FDF0E6;}}
.note.risk {{border-left-color:{RED}; background:#FCEDEB;}}
.note.ok {{border-left-color:{GREEN}; background:#EEF6F1;}}
.tag {{display:inline-block; padding:1px 8px; border-radius:10px; font-size:.74rem; font-weight:600; background:{LIGHT}; color:{CHARCOAL}; border:1px solid {LINE}; margin-right:4px;}}
.stTabs [data-baseweb="tab-list"] {{gap:2px; border-bottom:2px solid {LINE};}}
.stTabs [data-baseweb="tab"] {{font-weight:600; padding:8px 16px;}}
.stTabs [aria-selected="true"] {{color:{CHARCOAL}; border-bottom:3px solid {AMBER};}}
div[data-testid="stMetric"] {{background:white; border:1px solid {LINE}; border-top:4px solid {AMBER}; padding:10px 14px; border-radius:4px;}}
section[data-testid="stSidebar"] [data-testid="stTooltipIcon"] button {{background:transparent; border:0;}}
.mf-wrap {{overflow:auto; max-height:640px; border:1px solid #BFBFBF; border-radius:4px;}}
.mf {{border-collapse:separate; border-spacing:0; font-size:13px; width:100%; font-variant-numeric:tabular-nums;}}
.mf th {{padding:5px 8px; text-align:center; white-space:nowrap; font-weight:700; position:sticky; top:0; z-index:2; border:0;}}
.mf th.s {{font-weight:600; font-size:11.5px; top:29px;}}
.mf td {{padding:4px 9px; text-align:center; white-space:nowrap; border:0; border-top:1px solid #EFEFEF; color:#1F2328; background:#fff;}}
.mf tr.top td {{border-top:1px solid #8A8A8A;}}
.mf td.l, .mf th.l {{border-left:1px solid #BFBFBF;}}
.mf .band {{position:sticky; left:0; font-weight:700; background:#fff; z-index:1; border-right:1px solid #8A8A8A;}}
.mf th.band {{z-index:3; color:#1F2328;}}
.mf td.g {{background:#D8E4BC;}} .mf td.p {{background:#FCD5B4;}}
.mf tr.sec-row td {{background:{CHARCOAL}; color:{YELLOW}; font-weight:700; text-align:left;}}
.lg {{display:inline-block; width:13px; height:13px; border:1px solid #BFBFBF; vertical-align:-2px; margin:0 6px 0 0;}}
.pv {{padding:5px 10px; border-radius:4px 4px 0 0; font-weight:700; font-size:.9rem; margin-bottom:-6px;}}
.pv span {{font-weight:400; font-size:.8rem;}}
section[data-testid="stSidebar"] .stDownloadButton button, section[data-testid="stSidebar"] .stDownloadButton button * {{color:{CHARCOAL} !important; background:{AMBER};}}
.stDownloadButton button, .stButton button[kind="primary"] {{background:{AMBER}; color:{CHARCOAL}; border:0; font-weight:700;}}
</style>
"""


def setup(title="Market Finding Studio"):
    st.set_page_config(page_title=title, page_icon="📶", layout="wide", initial_sidebar_state="expanded")
    register_plotly()
    st.markdown(CSS, unsafe_allow_html=True)


def banner(title: str, sub: str = ""):
    st.markdown(f'<div class="ioh-banner"><h1>{title}</h1><p>{sub}</p></div>', unsafe_allow_html=True)


def section(title: str, sub: str = ""):
    s = f"<p>{sub}</p>" if sub else ""
    st.markdown(f'<div class="sec"><h3>{title}</h3>{s}</div>', unsafe_allow_html=True)


def kpi(label: str, value: str, delta: str = "", tone: str = "", delta_tone: str = ""):
    d = f'<div class="d {delta_tone}">{delta}</div>' if delta else ""
    st.markdown(f'<div class="kpi {tone}"><div class="l">{label}</div><div class="v">{value}</div>{d}</div>',
                unsafe_allow_html=True)


def note(text: str, kind: str = ""):
    st.markdown(f'<div class="note {kind}">{text}</div>', unsafe_allow_html=True)


def style_fig(fig, height=380, title=None):
    fig.update_layout(height=height, template="ioh",
                      legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="left", x=0, title_text=""),
                      margin=dict(l=10, r=10, t=55, b=10))
    if title:
        fig.update_layout(title=title)
    return fig


