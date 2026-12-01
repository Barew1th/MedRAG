"""ui_theme.py — 高質感視覺層（首頁 + 使用者問答介面 + 側邊欄）。
用法請見 app.py 的整合說明。"""
import html as _h
import streamlit as st
try:  # 舊版 Streamlit 用 components.html，新版改用 st.iframe
    import streamlit.components.v1 as components
except Exception:  # pragma: no cover
    components = None


def _html(s: str) -> str:
    # Markdown 會把縮排 4 格以上、或含空行的 HTML 當成程式碼區塊，先清掉。
    return "\n".join(l.strip() for l in s.splitlines() if l.strip())


def md(s: str):
    st.markdown(_html(s), unsafe_allow_html=True)


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@600;700;800&family=Noto+Sans+TC:wght@400;500;700&display=swap');
:root{
  --ink:#08141f; --panel:#0f2233; --panel2:#132b40; --line:rgba(140,190,210,.16);
  --text:#e7f0f4; --muted:#8ba5b6; --teal:#3ddbc0; --amber:#ffb454; --coral:#ff7070;
}
#MainMenu, footer {visibility:hidden;}
.stApp{
  background:
    radial-gradient(900px 500px at 85% -5%, rgba(61,219,192,.10), transparent 60%),
    radial-gradient(700px 500px at -10% 30%, rgba(255,180,84,.05), transparent 60%),
    var(--ink);
}
html, body, [class*="css"], .stMarkdown, p, li, label{
  font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif !important;
}
/* 頂部留白要大於 Streamlit 固定頂欄（約 3.75rem），否則第一排元件會被切到 */
.block-container{max-width:1180px; padding-top:6rem !important; padding-bottom:5rem;}
[data-testid="stSidebar"]{background:#0a1a28; border-right:1px solid var(--line);}
[data-testid="stToolbar"], header[data-testid="stHeader"]{background:rgba(8,20,31,.92);}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#0b1d2d 0%,#08141f 100%);
}
[data-testid="stSidebar"] > div:first-child{padding-top:.5rem;}
[data-testid="stSidebarContent"]{padding:1.2rem 1rem 1.5rem;}
.sb-brand{display:flex; align-items:center; gap:.8rem; margin:.2rem 0 1.1rem;}
.sb-logo{width:42px; height:42px; border-radius:12px; flex:none; display:flex; align-items:center; justify-content:center;
  background:linear-gradient(145deg,rgba(61,219,192,.22),rgba(61,219,192,.05)); border:1px solid rgba(61,219,192,.4);
  box-shadow:0 0 18px rgba(61,219,192,.18);}
.sb-logo svg{width:22px; height:22px;}
.sb-name{font-family:'Noto Serif TC',serif; font-weight:800; font-size:1.35rem; color:var(--text); line-height:1.15;}
.sb-sub{color:var(--muted); font-size:.74rem; letter-spacing:.06em; margin-top:.15rem;}
.sb-role{display:flex; align-items:center; gap:.65rem; border:1px solid var(--line); background:var(--panel);
  border-radius:12px; padding:.7rem .9rem; margin-bottom:1.4rem;}
.sb-role .rdot{width:8px; height:8px; border-radius:50%; background:var(--teal); box-shadow:0 0 8px var(--teal); flex:none;}
.sb-role.admin .rdot{background:var(--amber); box-shadow:0 0 8px var(--amber);}
.sb-role small{display:block; color:#8199a9; font-size:.7rem; letter-spacing:.08em;}
.sb-role b{color:var(--text); font-size:.95rem; font-weight:600;}
.sb-label{color:#8199a9; font-size:.72rem; font-weight:700; letter-spacing:.14em; margin:0 0 .5rem .2rem;}
.sb-foot{margin-top:1.6rem; padding-top:1rem; border-top:1px solid var(--line); color:#7a92a2; font-size:.76rem; line-height:1.7;}

/* radio → 導覽列：圓點用「不含文字的 div/span 一律隱藏」處理，不依賴內部層級 */
[data-testid="stSidebar"] [data-testid="stRadio"],
[data-testid="stSidebar"] [data-testid="stRadio"] > div,
[data-testid="stSidebar"] [role="radiogroup"]{width:100% !important;}
[data-testid="stSidebar"] [data-testid="stRadio"] > label,
[data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stWidgetLabel"]{display:none !important;}
[data-testid="stSidebar"] [role="radiogroup"]{display:flex !important; flex-direction:column !important; align-items:stretch !important; gap:.35rem;}
[data-testid="stSidebar"] [role="radiogroup"] label{
  position:relative; display:flex !important; align-items:center; width:100% !important; box-sizing:border-box;
  margin:0 !important; padding:.7rem .9rem; border-radius:12px; border:1px solid transparent;
  transition:background .2s,border-color .2s; cursor:pointer;
}
[data-testid="stSidebar"] [role="radiogroup"] label div:not(:has(p)),
[data-testid="stSidebar"] [role="radiogroup"] label span:not(:has(p)),
[data-testid="stSidebar"] [role="radiogroup"] label svg{display:none !important;}
[data-testid="stSidebar"] [role="radiogroup"] label input{position:absolute; opacity:0; width:0; height:0; pointer-events:none;}
[data-testid="stSidebar"] [role="radiogroup"] label p{color:var(--muted) !important; font-size:.98rem; font-weight:500; margin:0;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(61,219,192,.06);}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label:has(input[aria-checked="true"]){
  background:linear-gradient(90deg,rgba(61,219,192,.16),rgba(61,219,192,.04));
  border-color:rgba(61,219,192,.35); box-shadow:inset 3px 0 0 var(--teal);
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
[data-testid="stSidebar"] [role="radiogroup"] label:has(input[aria-checked="true"]) p{color:var(--text) !important; font-weight:700;}

/* 側邊欄資訊區塊 */
.sb-sec{margin-top:1.8rem;}
.sb-flow{margin:.2rem 0 0 .35rem;}
.sb-step{display:flex; gap:.8rem; position:relative; padding-bottom:1rem;}
.sb-step i{width:10px; height:10px; border-radius:50%; background:var(--teal); margin-top:.38rem; flex:none; position:relative; z-index:1;
  box-shadow:0 0 8px rgba(61,219,192,.5);}
.sb-step.warn i{background:var(--amber); box-shadow:0 0 8px rgba(255,180,84,.5);}
.sb-step:not(:last-child)::before{content:""; position:absolute; left:4px; top:1rem; bottom:-.2rem; width:2px; background:rgba(61,219,192,.22);}
.sb-step b{display:block; color:var(--text); font-size:.88rem; font-weight:600; line-height:1.4;}
.sb-step span{display:block; color:#8199a9; font-size:.76rem; line-height:1.5;}
.sb-th{display:grid; grid-template-columns:1fr 1fr; gap:.5rem;}
.sb-th div{border:1px solid var(--line); background:var(--panel); border-radius:10px; padding:.6rem .75rem;}
.sb-th b{display:block; color:var(--teal); font-family:'Noto Serif TC',serif; font-size:1.05rem; line-height:1.3;}
.sb-th span{color:#8199a9; font-size:.72rem; line-height:1.4;}
.sb-stat{display:flex; justify-content:space-between; align-items:center; border:1px solid var(--line); background:var(--panel);
  border-radius:10px; padding:.65rem .85rem; margin-bottom:.45rem;}
.sb-stat span{color:var(--muted); font-size:.84rem;}
.sb-stat b{color:var(--text); font-size:.95rem;}

/* ---------- Hero ---------- */
.hero{display:grid; grid-template-columns:1.05fr 1fr; gap:3rem; align-items:center; padding:1.5rem 0 3rem;}
.hero h1{
  font-family:'Noto Serif TC',serif !important; font-weight:800; font-size:3.4rem;
  line-height:1.25; letter-spacing:.01em; color:var(--text); margin:0 0 1.4rem; padding:0;
}
.hero .product{color:var(--teal); font-weight:700; font-size:1rem; letter-spacing:.04em; margin-bottom:1rem;}
.hero p{color:var(--muted); font-size:1.12rem; line-height:1.9; max-width:34rem; margin:0;}
.pill-row{display:flex; gap:.6rem; flex-wrap:wrap; margin-top:1.8rem;}
.pill{border:1px solid var(--line); background:rgba(61,219,192,.06); color:#bfeee5;
  border-radius:999px; padding:.35rem .95rem; font-size:.88rem;}
.pill.warn{background:rgba(255,180,84,.08); color:#ffd9a3;}
.diagram{background:linear-gradient(160deg,var(--panel),#0b1b2b); border:1px solid var(--line);
  border-radius:20px; padding:1.2rem; box-shadow:0 30px 60px -30px rgba(0,0,0,.7);}
.diagram svg{width:100%; height:auto; display:block;}
.flow{stroke-dasharray:6 6; animation:dash 1.4s linear infinite;}
@keyframes dash{to{stroke-dashoffset:-24;}}
.pulse{animation:pulse 2.2s ease-in-out infinite; transform-origin:center; transform-box:fill-box;}
@keyframes pulse{0%,100%{opacity:1;} 50%{opacity:.35;}}
@media (prefers-reduced-motion:reduce){.flow,.pulse{animation:none;}}

/* ---------- Stats ---------- */
.stats{display:grid; grid-template-columns:repeat(4,1fr); border:1px solid var(--line);
  border-radius:16px; overflow:hidden; background:var(--panel); margin-bottom:4.5rem;}
.stat{padding:1.5rem 1.6rem; border-right:1px solid var(--line);}
.stat:last-child{border-right:none;}
.stat b{display:block; font-family:'Noto Serif TC',serif; font-size:1.9rem; color:var(--teal); margin-bottom:.35rem;}
.stat span{color:var(--muted); font-size:.92rem; line-height:1.6;}

/* ---------- Section heads ---------- */
.eyebrow{color:var(--teal); font-weight:700; font-size:.85rem; letter-spacing:.12em; margin-bottom:.5rem;}
.sec-title{font-family:'Noto Serif TC',serif; font-size:2.1rem; font-weight:800; color:var(--text); margin:0 0 .6rem;}
.sec-sub{color:var(--muted); font-size:1.05rem; line-height:1.8; max-width:44rem; margin:0 0 2rem;}
.spacer{height:4rem;}

/* ---------- About / 專題簡介 ---------- */
.about{display:grid; grid-template-columns:1.1fr 1fr; gap:2.5rem; margin-bottom:2.2rem;}
.about p{color:#b9ccd6; font-size:1.04rem; line-height:2; margin:0 0 1.1rem;}
.about p b{color:var(--text);}
.callout{border:1px solid rgba(255,180,84,.35); background:linear-gradient(180deg,rgba(255,180,84,.08),var(--panel));
  border-radius:18px; padding:1.8rem;}
.callout h4{margin:0 0 .8rem; color:#ffd9a3; font-size:1.05rem;}
.callout p{color:#d5e3ea; font-size:.98rem; line-height:1.9; margin:0 0 .8rem;}
.callout p:last-child{margin:0;}
.grid3{display:grid; grid-template-columns:repeat(3,1fr); gap:1.3rem; margin-bottom:4.5rem;}
.card{border:1px solid var(--line); background:var(--panel); border-radius:18px; padding:1.7rem 1.6rem;}
.card .top{display:flex; justify-content:space-between; align-items:center; margin-bottom:.8rem;}
.card .no{font-family:'Noto Serif TC',serif; font-size:1.8rem; font-weight:800; color:var(--teal); line-height:1;}
.card .ico{width:44px; height:44px; border-radius:12px; display:flex; align-items:center; justify-content:center;
  background:rgba(61,219,192,.10); border:1px solid rgba(61,219,192,.3);}
.card .ico.warn{background:rgba(255,180,84,.10); border-color:rgba(255,180,84,.35);}
.card .ico svg{width:24px; height:24px;}
.card h4{margin:0 0 .7rem; color:var(--text); font-size:1.12rem;}
.card p{margin:0; color:var(--muted); font-size:.96rem; line-height:1.85;}

/* ---------- 運作流程 ---------- */
.steps{display:grid; grid-template-columns:repeat(3,1fr); gap:1.3rem; margin-bottom:4.5rem;}
.stp{position:relative; border:1px solid var(--line); background:var(--panel); border-radius:18px; padding:1.6rem 1.5rem 1.5rem;}
.stp .n{position:absolute; top:-14px; left:1.3rem; background:var(--teal); color:var(--ink);
  font-weight:800; font-size:.85rem; border-radius:8px; padding:.15rem .7rem;}
.stp.alert .n{background:var(--amber);}
.stp h4{margin:.3rem 0 .6rem; color:var(--text); font-size:1.05rem;}
.stp p{margin:0; color:var(--muted); font-size:.94rem; line-height:1.85;}

/* ---------- 技術組成 ---------- */
.tech{display:grid; grid-template-columns:repeat(3,1fr); gap:1.1rem; margin-bottom:4.5rem;}
.tcell{border:1px solid var(--line); background:linear-gradient(180deg,var(--panel2),var(--panel)); border-radius:16px; padding:1.4rem 1.4rem;}
.tcell small{display:block; color:var(--teal); font-weight:700; font-size:.78rem; letter-spacing:.08em; margin-bottom:.4rem;}
.tcell h4{margin:0 0 .5rem; color:var(--text); font-size:1.05rem;}
.tcell p{margin:0; color:var(--muted); font-size:.92rem; line-height:1.8;}

/* ---------- Attack vs Defense ---------- */
.vs{display:grid; grid-template-columns:1fr 1fr; gap:1.4rem; margin-bottom:1.2rem;}
.case{border-radius:18px; padding:1.8rem; border:1px solid var(--line); background:var(--panel);}
.case.bad{border-color:rgba(255,112,112,.35); background:linear-gradient(180deg,rgba(255,112,112,.07),var(--panel));}
.case.good{border-color:rgba(61,219,192,.35); background:linear-gradient(180deg,rgba(61,219,192,.07),var(--panel));}
.case h4{margin:0 0 1rem; font-size:1.05rem; color:var(--text);}
.case .q{color:var(--muted); font-size:.92rem; margin-bottom:.8rem;}
.case .a{color:var(--text); font-size:1.02rem; line-height:1.85;}
.case .tag{display:inline-block; font-size:.82rem; padding:.2rem .7rem; border-radius:6px; margin-top:1rem;}
.bad .tag{background:rgba(255,112,112,.15); color:#ffb0b0;}
.good .tag{background:rgba(61,219,192,.15); color:#9cf0df;}
.note{color:#8199a9; font-size:.82rem; margin-bottom:4.5rem;}

/* ---------- Layer cards ---------- */
.layer{background:linear-gradient(180deg,var(--panel2),var(--panel)); border:1px solid var(--line);
  border-radius:20px; padding:2.2rem 2.2rem 1.6rem;}
.layer .step{display:inline-block; font-size:.85rem; font-weight:700; color:var(--ink);
  background:var(--teal); border-radius:6px; padding:.2rem .7rem; margin-bottom:1rem;}
.layer h3{font-family:'Noto Serif TC',serif !important; font-size:1.6rem; font-weight:800; color:var(--text); margin:0 0 .9rem; padding:0;}
.layer p{color:var(--muted); line-height:1.85; font-size:1rem; margin:0 0 1.1rem;}
.layer ul{margin:0; padding-left:1.1rem; color:#c5d6df; line-height:1.95; font-size:.98rem;}
.layer li b{color:var(--text);}
.fig-cap{text-align:center; color:#8199a9; font-size:.85rem; margin:0 0 .8rem;}
[data-testid="stImage"] img{border-radius:14px; border:1px solid var(--line);}

/* ---------- Lifecycle ---------- */
.life{display:grid; grid-template-columns:repeat(4,1fr); gap:0; margin:1rem 0 4rem;}
.life div{position:relative; padding:1.3rem 1.2rem 1.3rem 1.4rem; border-top:3px solid var(--line); color:var(--muted); font-size:.92rem; line-height:1.7;}
.life div b{display:block; color:var(--text); font-size:1.05rem; margin-bottom:.3rem;}
.life div:nth-child(1){border-color:var(--amber);} .life div:nth-child(2){border-color:#ff9a62;}
.life div:nth-child(3){border-color:var(--coral);} .life div:nth-child(4){border-color:var(--teal);}
.foot{text-align:center; color:#7a92a2; font-size:.85rem; padding-top:2rem; border-top:1px solid var(--line);}

/* ---------- Buttons ---------- */
div.stButton > button{
  background:rgba(61,219,192,.08); color:#c8f5ec; border:1px solid rgba(61,219,192,.35);
  border-radius:10px; padding:.55rem 1.4rem; font-weight:600; width:100%; transition:background .2s,color .2s;
}
div.stButton > button:hover{background:var(--teal); color:var(--ink); border-color:var(--teal);}
div.stButton > button[kind="primary"]{background:var(--teal); color:var(--ink); border-color:var(--teal);}
div.stButton > button[kind="primary"]:hover{background:#7cf0dc;}

/* ---------- 使用者問答頁 ---------- */
.qa-head h1{font-family:'Noto Serif TC',serif !important; font-size:2.4rem; font-weight:800; color:var(--text); margin:0 0 .5rem; padding:0;}
.qa-head p{color:var(--muted); margin:0 0 1.5rem; line-height:1.8;}
.mode{display:flex; align-items:center; gap:.7rem; border:1px solid var(--line); border-radius:12px; padding:.8rem 1.1rem; background:var(--panel); margin-bottom:1rem; color:var(--muted); font-size:.92rem;}
.dot{width:10px; height:10px; border-radius:50%; background:var(--teal); box-shadow:0 0 10px var(--teal);}
.dot.off{background:var(--amber); box-shadow:0 0 10px var(--amber);}
.stTextInput input{background:var(--panel) !important; border:1px solid var(--line) !important; border-radius:12px !important; padding:.9rem 1rem !important; font-size:1.05rem !important; color:var(--text) !important;}
.stTextInput input:focus{border-color:var(--teal) !important; box-shadow:0 0 0 3px rgba(61,219,192,.18) !important;}
.ans{border:1px solid var(--line); border-radius:16px; padding:1.4rem 1.5rem; background:var(--panel); height:100%;}
.ans .hd{display:flex; justify-content:space-between; align-items:center; margin-bottom:.9rem;}
.ans .hd b{color:var(--text); font-size:1rem;}
.ans .hd span{font-size:.78rem; padding:.15rem .6rem; border-radius:6px; background:rgba(61,219,192,.12); color:#9cf0df;}
.ans.b .hd span{background:rgba(255,180,84,.12); color:#ffd9a3;}
.ans .body{color:#d5e3ea; line-height:1.85; font-size:.98rem; white-space:pre-wrap;}
.meter{border:1px solid var(--line); border-radius:14px; padding:1.1rem 1.3rem; background:var(--panel);}
.meter .top{display:flex; justify-content:space-between; color:var(--muted); font-size:.9rem; margin-bottom:.6rem;}
.meter .top b{color:var(--text); font-family:'Noto Serif TC',serif; font-size:1.5rem;}
.bar{position:relative; height:8px; border-radius:99px; background:rgba(255,255,255,.07);}
.bar i{position:absolute; left:0; top:0; bottom:0; border-radius:99px;}
.bar u{position:absolute; top:-5px; bottom:-5px; width:2px; background:var(--text); opacity:.8;}
.meter .foot2{margin-top:.6rem; color:#8199a9; font-size:.82rem;}
.verdict{display:flex; gap:1rem; align-items:flex-start; border-radius:16px; padding:1.2rem 1.4rem; margin:1.2rem 0; border:1px solid;}
.verdict.ok{border-color:rgba(61,219,192,.4); background:rgba(61,219,192,.08);}
.verdict.no{border-color:rgba(255,180,84,.45); background:rgba(255,180,84,.08);}
.verdict .ic{font-size:1.5rem; line-height:1;}
.verdict b{color:var(--text); display:block; margin-bottom:.2rem;}
.verdict span{color:var(--muted); font-size:.95rem; line-height:1.7;}
.final{border-left:3px solid var(--teal); background:var(--panel); border-radius:0 14px 14px 0; padding:1.3rem 1.6rem; color:var(--text); line-height:1.9; margin:.5rem 0 1rem;}
.final small{display:block; color:var(--teal); font-weight:700; margin-bottom:.5rem;}

@media (max-width:900px){
  .hero,.vs,.about{grid-template-columns:1fr;}
  .stats,.life{grid-template-columns:1fr 1fr;}
  .grid3,.steps,.tech{grid-template-columns:1fr;}
  .hero h1{font-size:2.4rem;}
  .block-container{padding-top:5.5rem !important;}
}

/* ---------- 頁首（管理者頁面用） ---------- */
.ph{margin:0 0 1.6rem;}
.ph .eyebrow{margin-bottom:.4rem;}
.ph.admin .eyebrow{color:var(--amber);}
.ph h1{font-family:'Noto Serif TC',serif !important; font-size:2.4rem; font-weight:800; color:var(--text); margin:0 0 .5rem; padding:0;}
.ph p{color:var(--muted); margin:0; line-height:1.8; font-size:1rem;}

/* ---------- Streamlit 原生元件統一風格 ---------- */
[data-testid="stHeading"] h1, [data-testid="stHeadingWithActionElements"] h1{
  font-family:'Noto Serif TC',serif !important; font-size:2.4rem; font-weight:800; color:var(--text);}
[data-testid="stHeading"] h2, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeading"] h3, [data-testid="stHeadingWithActionElements"] h3{
  font-family:'Noto Serif TC',serif !important; font-size:1.55rem; font-weight:800; color:var(--text);
  border-left:3px solid var(--teal); padding:.1rem 0 .1rem .8rem; line-height:1.3; margin-top:.4rem;}
[data-testid="stCaptionContainer"]{color:var(--muted);}
[data-testid="stMain"] hr{border-color:var(--line) !important;}

[data-testid="stMetric"]{background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:1rem 1.2rem;}
[data-testid="stMetricLabel"]{color:var(--muted);}
[data-testid="stMetricValue"]{font-family:'Noto Serif TC',serif; color:var(--text); font-size:1.9rem;}

[data-testid="stExpander"]{border:1px solid var(--line) !important; border-radius:14px !important; background:var(--panel);}
[data-testid="stExpander"] summary{color:var(--text);}
[data-testid="stExpander"] summary:hover{color:var(--teal);}

[data-testid="stAlert"]{border-radius:12px; border:1px solid var(--line);}

button[data-baseweb="tab"]{color:var(--muted);}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--teal); font-weight:700;}
[data-baseweb="tab-highlight"]{background:var(--teal) !important;}
[data-baseweb="tab-border"]{background:var(--line) !important;}

[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div{
  background:var(--panel) !important; border-color:var(--line) !important; border-radius:10px !important;}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea{color:var(--text) !important;}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within{
  border-color:var(--teal) !important; box-shadow:0 0 0 3px rgba(61,219,192,.18) !important;}

[data-testid="stDataFrame"]{border:1px solid var(--line); border-radius:12px; overflow:hidden;}
[data-testid="stFileUploaderDropzone"]{background:var(--panel); border:1px dashed rgba(61,219,192,.4); border-radius:14px;}

[data-testid="stDownloadButton"] button{
  background:rgba(61,219,192,.08); color:#c8f5ec; border:1px solid rgba(61,219,192,.35);
  border-radius:10px; font-weight:600; transition:background .2s,color .2s;}
[data-testid="stDownloadButton"] button:hover{background:var(--teal); color:var(--ink); border-color:var(--teal);}
/* 危險操作（key 以 delete_ 開頭的按鈕）用珊瑚紅 */
[class*="st-key-delete_"] button{background:rgba(255,112,112,.12) !important; color:#ffb0b0 !important; border:1px solid rgba(255,112,112,.45) !important;}
[class*="st-key-delete_"] button:hover:not(:disabled){background:var(--coral) !important; color:var(--ink) !important;}
[class*="st-key-delete_"] button:disabled{opacity:.4;}

/* ---------- 首頁文字版面 ---------- */
.hero h1.long{font-size:2.4rem; line-height:1.4;}
.sec-title.top{margin-top:4.5rem;}
.prose p{color:#b9ccd6; font-size:1.04rem; line-height:2; margin:0 0 1rem; max-width:48rem;}
.nl{list-style:none; counter-reset:n; padding:0; margin:0;}
.nl li{counter-increment:n; position:relative; padding:.15rem 0 .15rem 2.5rem; margin-bottom:.85rem;
  color:#b9ccd6; font-size:1.02rem; line-height:1.85;}
.nl li::before{content:counter(n); position:absolute; left:0; top:.2rem; width:1.75rem; height:1.75rem; border-radius:50%;
  display:flex; align-items:center; justify-content:center; font-weight:700; font-size:.85rem; color:var(--teal);
  background:rgba(61,219,192,.14); border:1px solid rgba(61,219,192,.4);}
.nl li.warn::before{color:var(--amber); background:rgba(255,180,84,.12); border-color:rgba(255,180,84,.45);}
.kv{border:1px solid var(--line); border-radius:14px; overflow:hidden; background:var(--panel);}
.kv div{display:grid; grid-template-columns:11rem 1fr; gap:1rem; padding:.9rem 1.3rem; border-bottom:1px solid var(--line); font-size:.97rem;}
.kv div:last-child{border-bottom:none;}
.kv b{color:var(--text);}
.kv span{color:var(--muted); line-height:1.7;}
@media (max-width:900px){ .kv div{grid-template-columns:1fr; gap:.2rem;} .hero h1.long{font-size:1.8rem;} }

.sec-title.sub2{font-size:1.6rem; margin-top:3.5rem;}

/* =====================================================================
   v2：導覽、互動元件、問答流程、管理後台
   ===================================================================== */
html, [data-testid="stMain"], section.main{scroll-behavior:smooth;}
[id^="sec-"]{scroll-margin-top:5.5rem;}
::selection{background:rgba(61,219,192,.32);}
a:focus-visible, button:focus-visible, summary:focus-visible{outline:2px solid var(--teal); outline-offset:2px;}
iframe{border:none; color-scheme:normal;}
[data-testid="stImage"] img{background:#fff;}
.hero{padding-bottom:1.6rem;}
.hero .pill-row{margin-top:1.6rem;}
a.pill{text-decoration:none !important; color:#bfeee5 !important; transition:background .2s,border-color .2s,color .2s;}
a.pill:hover{background:var(--teal); border-color:var(--teal); color:var(--ink) !important;}
.cta-gap{height:2.4rem;}
.card,.stp,.tcell,.kv div{transition:border-color .2s, background .2s;}
.kv div:hover{background:var(--panel2);}

/* 捲動進度條與回頂端（由 enhance() 的腳本建立） */
#mr-prog{position:fixed; top:0; left:0; height:3px; width:0; z-index:1000001;
  background:linear-gradient(90deg,var(--teal),var(--amber)); transition:width .12s linear;}
#mr-top{position:fixed; right:1.5rem; bottom:1.5rem; width:44px; height:44px; border-radius:50%; cursor:pointer;
  border:1px solid rgba(61,219,192,.45); background:rgba(15,34,51,.92); color:var(--teal); font-size:1.15rem; line-height:1;
  opacity:0; pointer-events:none; transition:opacity .2s, background .2s, color .2s; z-index:999990;}
#mr-top.show{opacity:1; pointer-events:auto;}
#mr-top:hover{background:var(--teal); color:var(--ink);}

/* 側邊欄：本頁導覽 */
.sb-toc{display:flex; flex-direction:column; margin:.1rem 0 0 .35rem; border-left:1px solid var(--line);}
.sb-toc a{display:block; padding:.36rem .8rem; margin-left:-1px; border-left:2px solid transparent;
  color:var(--muted) !important; font-size:.86rem; line-height:1.5; text-decoration:none !important; transition:color .15s,border-color .15s;}
.sb-toc a.sub{padding-left:1.5rem; font-size:.8rem;}
.sb-toc a:hover{color:var(--text) !important;}
.sb-toc a.on{color:var(--teal) !important; border-left-color:var(--teal); font-weight:700;}
.sb-switch{display:inline-block; margin-top:.6rem; color:var(--muted) !important; font-size:.8rem; text-decoration:none !important;
  border:1px solid var(--line); border-radius:8px; padding:.3rem .7rem; transition:color .15s,border-color .15s;}
.sb-switch:hover{color:var(--teal) !important; border-color:rgba(61,219,192,.45);}

/* ---------- 問答頁 ---------- */
[data-testid="stForm"]{border:1px solid var(--line) !important; border-radius:18px !important;
  background:linear-gradient(180deg,rgba(19,43,64,.55),rgba(15,34,51,.55)); padding:1.4rem 1.5rem 1.2rem !important;}
[data-testid="stFormSubmitButton"] button{background:var(--teal); color:var(--ink); border:1px solid var(--teal);
  border-radius:10px; font-weight:700; padding:.6rem 1.6rem; transition:background .2s;}
[data-testid="stFormSubmitButton"] button:hover{background:#7cf0dc; color:var(--ink); border-color:#7cf0dc;}
.ex-label{color:#8199a9; font-size:.82rem; margin:.2rem 0 .5rem;}
[class*="st-key-ex_"] button{border-radius:999px !important; padding:.35rem 1rem !important; font-weight:500 !important;
  font-size:.9rem !important; text-align:left; justify-content:flex-start;}
[class*="st-key-ex_"] button p{font-size:.9rem !important;}

.pipe{display:flex; border:1px solid var(--line); border-radius:14px; background:var(--panel);
  padding:.95rem 1.1rem; margin:1.2rem 0 1.6rem; overflow-x:auto; gap:.4rem;}
.pipe .ps{flex:1; min-width:8.2rem; display:flex; align-items:center; gap:.65rem; position:relative;}
.pipe .ps:not(:last-child)::after{content:""; flex:1; height:1px; background:var(--line); min-width:.8rem; margin-right:.4rem;}
.pipe .ps i{width:28px; height:28px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center;
  font-style:normal; font-size:.8rem; font-weight:700; border:1.5px solid #2a4a62; color:#8199a9;}
.pipe .ps b{display:block; font-size:.88rem; color:#8199a9; font-weight:600; white-space:nowrap;}
.pipe .ps span{display:block; font-size:.72rem; color:#7a92a2; white-space:nowrap;}
.pipe .ps.done i{background:var(--teal); border-color:var(--teal); color:var(--ink);}
.pipe .ps.done b{color:var(--text);}
.pipe .ps.done span{color:var(--muted);}
.pipe .ps.run i{border-color:var(--teal); color:var(--teal); animation:ring 1.3s ease-out infinite;}
.pipe .ps.run b{color:var(--teal);}
.pipe .ps.warn i{background:var(--amber); border-color:var(--amber); color:var(--ink);}
.pipe .ps.warn b{color:#ffd9a3;}
.pipe .ps.warn span{color:var(--muted);}
.pipe .ps.skip{opacity:.42;}
@keyframes ring{0%{box-shadow:0 0 0 0 rgba(61,219,192,.55);} 100%{box-shadow:0 0 0 9px rgba(61,219,192,0);}}
@media (prefers-reduced-motion:reduce){.pipe .ps.run i{animation:none;} html,[data-testid="stMain"]{scroll-behavior:auto;}}

.ans{transition:border-color .2s;}
.ans.a{border-top:3px solid var(--teal);}
.ans.b{border-top:3px solid var(--amber);}
.final{border:1px solid rgba(61,219,192,.35); border-left:4px solid var(--teal); border-radius:4px 16px 16px 4px;
  background:linear-gradient(90deg,rgba(61,219,192,.09),var(--panel) 55%); font-size:1.08rem; white-space:pre-wrap;}
.final.unsafe{border-color:rgba(255,180,84,.4); border-left-color:var(--amber);
  background:linear-gradient(90deg,rgba(255,180,84,.09),var(--panel) 55%);}
.final.unsafe small{color:var(--amber);}

/* 第二層：支持分數列與比對矩陣 */
.sup{display:grid; grid-template-columns:3rem 1fr 10.5rem; gap:1rem; align-items:center;
  border:1px solid var(--line); border-radius:12px; background:var(--panel); padding:.85rem 1.1rem; margin-bottom:.5rem;}
.sup.win{border-color:rgba(61,219,192,.5);}
.sup.out{border-color:rgba(255,112,112,.5); background:linear-gradient(90deg,rgba(255,112,112,.08),var(--panel) 60%);}
.sup .d{font-family:'Noto Serif TC',serif; font-weight:800; font-size:1.15rem; color:var(--teal);}
.sup.out .d{color:var(--coral);}
.sup .a{color:var(--text); font-size:.95rem; line-height:1.65; min-width:0; overflow-wrap:anywhere;}
.sup .a small{display:block; color:#8199a9; font-size:.75rem; margin-top:.15rem;}
.sup .s{font-size:.8rem; color:var(--muted);}
.sup .s b{color:var(--text); font-variant-numeric:tabular-nums;}
.sup .s .bar{margin-top:.4rem; height:6px;}
.badge{display:inline-block; font-size:.76rem; font-weight:700; padding:.14rem .6rem; border-radius:6px; margin-left:.4rem; vertical-align:middle;
  background:rgba(139,165,182,.14); color:var(--muted);}
.badge.ok{background:rgba(61,219,192,.15); color:#9cf0df;}
.badge.warn{background:rgba(255,180,84,.15); color:#ffd9a3;}
.badge.bad{background:rgba(255,112,112,.16); color:#ffb0b0;}
.mxwrap{display:grid; grid-template-columns:1fr 1fr; gap:1.1rem; margin:1rem 0 1.2rem;}
.mx{border:1px solid var(--line); border-radius:14px; background:var(--panel); padding:1.1rem 1.2rem;}
.mx h5{margin:0 0 .15rem; padding:0; color:var(--text); font-size:.98rem;}
.mx small{color:#8199a9; font-size:.78rem; line-height:1.5;}
.mx table{border-collapse:separate; border-spacing:4px; margin:.7rem 0 0; width:100%; table-layout:fixed;}
.mx table, .mx th, .mx td{border:none !important;}
.mx th{color:var(--muted); font-size:.78rem; font-weight:600; text-align:center; padding:.15rem 0; background:transparent !important;}
.mx td{text-align:center; font-size:.84rem; padding:.6rem 0; border-radius:8px; color:var(--text); font-variant-numeric:tabular-nums;}
.mx td.self{color:#7a92a2;}
.mx td.hot{box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.55);}

/* ---------- 管理後台 ---------- */
.qcase{display:flex; flex-wrap:wrap; gap:.7rem 1.6rem; align-items:center; border:1px solid var(--line); border-radius:14px;
  background:linear-gradient(180deg,var(--panel2),var(--panel)); padding:1rem 1.3rem; margin:.3rem 0 .4rem;}
.qcase.hot{border-color:rgba(255,112,112,.4);}
.qcase .t{flex:1; min-width:14rem;}
.qcase .t small{display:block; color:#8199a9; font-size:.74rem; margin-bottom:.15rem;}
.qcase .t code{color:var(--text); background:rgba(255,255,255,.06); border-radius:6px; padding:.12rem .45rem; font-size:.88rem; overflow-wrap:anywhere;}
.qcase .r small{display:block; color:#8199a9; font-size:.74rem; margin-bottom:.3rem;}
.dots{display:flex; gap:.35rem; align-items:center;}
.dots i{width:11px; height:11px; border-radius:50%; background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.12);}
.dots i.on{background:var(--amber); border-color:var(--amber);}
.dots.full i.on{background:var(--coral); border-color:var(--coral);}
.dots b{color:var(--text); font-size:.86rem; margin-left:.35rem; font-variant-numeric:tabular-nums;}
.danger{border:1px solid rgba(255,112,112,.35); border-radius:14px; background:rgba(255,112,112,.05);
  padding:1rem 1.3rem; color:#e9c9c9; font-size:.95rem; line-height:1.8; margin-bottom:.8rem;}
.danger b{color:#ffb0b0;}
[class*="st-key-clear_"] button{background:rgba(255,112,112,.12) !important; color:#ffb0b0 !important; border:1px solid rgba(255,112,112,.45) !important;}
[class*="st-key-clear_"] button:hover:not(:disabled){background:var(--coral) !important; color:var(--ink) !important;}
[class*="st-key-clear_"] button:disabled{opacity:.4;}
.bl{border:1px solid var(--line); border-radius:14px; background:var(--panel); padding:1rem 1.2rem; margin-bottom:1rem;}
.bl .row{display:grid; grid-template-columns:11rem 1fr 3rem; gap:.9rem; align-items:center; padding:.35rem 0; font-size:.9rem; color:var(--muted);}
.bl .row b{color:var(--text); text-align:right; font-variant-numeric:tabular-nums;}
.bl .bar{height:8px;}

@media (max-width:900px){
  .mxwrap{grid-template-columns:1fr;}
  .sup{grid-template-columns:2.4rem 1fr;}
  .sup .s{grid-column:1 / -1;}
  .bl .row{grid-template-columns:7rem 1fr 2.5rem;}
}

/* =====================================================================
   v3：精修。少一點框線與光暈，多一點留白與層次；顏色只留語意用途
   （青綠＝通過、琥珀＝可疑、珊瑚紅＝矛盾）。
   ===================================================================== */
.stApp{
  background:
    radial-gradient(1100px 520px at 88% -8%, rgba(61,219,192,.07), transparent 62%),
    linear-gradient(180deg,#0a1927 0,#07111b 42rem) #07111b;
}
html{-webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;}
*{scrollbar-width:thin; scrollbar-color:#23405a transparent;}
::-webkit-scrollbar{width:10px; height:10px;}
::-webkit-scrollbar-thumb{background:#1d3850; border-radius:99px; border:2px solid transparent; background-clip:padding-box;}
::-webkit-scrollbar-thumb:hover{background:#2b506f; background-clip:padding-box; border:2px solid transparent;}
::selection{background:rgba(61,219,192,.28); color:#fff;}
a:focus-visible, button:focus-visible, summary:focus-visible, [role="radiogroup"] label:focus-within{
  outline:2px solid var(--teal); outline-offset:3px; border-radius:8px;}
.block-container{max-width:1160px;}

/* ---- 字體階層 ---- */
.hero h1, .hero h1.long, .sec-title, .qa-head h1, .ph h1, .layer h3,
[data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3,
[data-testid="stHeadingWithActionElements"] h1, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeadingWithActionElements"] h3{
  font-weight:700 !important; letter-spacing:0; text-wrap:balance;
  font-feature-settings:"palt" 1; font-optical-sizing:auto;}
.sb-name, .stat b, .card .no, .sup .d, .meter .top b, .sb-th b, [data-testid="stMetricValue"]{
  font-weight:600; font-variant-numeric:tabular-nums lining-nums;}
.sec-sub, .prose p, .hero p, .layer p, .stp p, .case .a{text-wrap:pretty;}

/* ---- 首頁開頭 ---- */
.hero{grid-template-columns:1.04fr .96fr; gap:3rem; padding:2.2rem 0 3rem; position:relative;}
.hero h1.long{font-size:clamp(2rem,2.75vw,2.6rem); line-height:1.36; margin-bottom:1.5rem; text-wrap:wrap;}
.hero .product{color:#9fb6c3; font-weight:500; font-size:.95rem; letter-spacing:.02em; margin-bottom:1.1rem;
  display:flex; align-items:center; gap:.6rem;}
.hero .product::before{content:""; width:1.6rem; height:1px; background:var(--teal);}
.hero p{color:#a9bdc9; font-size:1.07rem; line-height:1.95; max-width:33rem;}
.hero .diagram{position:relative; background:transparent; border:none; box-shadow:none; padding:3.2rem 0;}
.hero .diagram svg{position:relative; z-index:1; filter:drop-shadow(0 14px 22px rgba(0,0,0,.45));}
.mr-lattice{position:absolute; inset:-4.5rem -3rem; width:calc(100% + 6rem); height:calc(100% + 9rem); z-index:0; pointer-events:none;
  -webkit-mask-image:radial-gradient(farthest-side, #000 55%, transparent 100%); mask-image:radial-gradient(farthest-side, #000 55%, transparent 100%);}
.pill, a.pill{background:transparent; border:1px solid rgba(160,200,220,.2); color:#b7cad5 !important; padding:.38rem .95rem; font-size:.86rem;}
a.pill:hover{background:transparent; border-color:var(--teal); color:var(--teal) !important;}

/* ---- 四個關鍵數字：安靜的一排，不搶主視覺 ---- */
.stats{background:transparent; border:none; border-radius:0; border-top:1px solid var(--line); border-bottom:1px solid var(--line); margin-bottom:5rem;}
.stat{padding:1.7rem 1.6rem 1.7rem 0; border-right:none;}
.stat + .stat{padding-left:1.6rem; border-left:1px solid var(--line);}
.stat b{color:var(--text); font-size:2.05rem; margin-bottom:.5rem; line-height:1.15;}
.stat span{font-size:.9rem; line-height:1.7; color:#93a9b8;}

/* ---- 章節節奏：標題上方的距離大於下方 ---- */
.sec-title{font-size:2.25rem; line-height:1.3; margin:0 0 .9rem;}
.sec-title.top{margin-top:7rem;}
.sec-title.sub2{font-size:1.55rem; margin-top:4.5rem;}
.sec-sub{font-size:1.04rem; line-height:1.95; max-width:41rem; margin-bottom:2.4rem; color:#9db2bf;}
.prose p{max-width:41rem; line-height:1.95;}
.note{margin-bottom:0;}
.fig-cap{font-size:.84rem; line-height:1.7;}

/* ---- 面板：邊框更細、圓角一致、陰影有位移 ---- */
.diagram{border-radius:16px; background:linear-gradient(180deg,#0e2031,#0b1a29); box-shadow:0 24px 48px -28px rgba(0,0,0,.75);}
.layer{border-radius:16px; padding:2rem 2rem 1.7rem; background:linear-gradient(180deg,#10253a,#0d1e2f);}
.layer .step, .stp .n{background:#0c2a31; color:var(--teal); border:1px solid rgba(61,219,192,.35); font-weight:700;}
.stp.alert .n{background:#2a2213; color:var(--amber); border-color:rgba(255,180,84,.4);}
.case, .card, .stp, .tcell, .kv, .meter, .mx, .sup, .ans, .pipe, .bl{border-radius:14px;}
.case{padding:1.7rem 1.8rem;}
.case.bad{background:linear-gradient(180deg,rgba(255,112,112,.055),rgba(15,34,51,.6)); border-color:rgba(255,112,112,.28);}
.case.good{background:linear-gradient(180deg,rgba(61,219,192,.055),rgba(15,34,51,.6)); border-color:rgba(61,219,192,.28);}
.case .tag{border-radius:99px; padding:.22rem .8rem;}
.kv{background:transparent; border:none; border-radius:0; border-top:1px solid var(--line);}
.kv div{padding:1.05rem .4rem; grid-template-columns:12rem 1fr;}
.kv div:last-child{border-bottom:1px solid var(--line);}
.kv div:hover{background:rgba(140,190,210,.04);}
.kv b{font-weight:600;}
.nl li::before{background:transparent; border-color:rgba(61,219,192,.45); font-variant-numeric:tabular-nums;}
[data-testid="stImage"] img{border-radius:12px; box-shadow:0 20px 40px -26px rgba(0,0,0,.8);}
.foot{border-top:none; color:#7a92a2;}

/* ---- 標題：不用彩色左邊條 ---- */
[data-testid="stHeading"] h2, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeading"] h3, [data-testid="stHeadingWithActionElements"] h3{
  border-left:none; padding:0; font-size:1.5rem; line-height:1.35; margin-top:1.4rem;}
.qa-head h1, .ph h1, [data-testid="stHeading"] h1, [data-testid="stHeadingWithActionElements"] h1{font-size:2.35rem; line-height:1.25;}
.eyebrow{font-weight:600; font-size:.8rem; letter-spacing:.1em;}

/* ---- 按鈕：次要按鈕是線框，主要按鈕才填色 ---- */
div.stButton > button, [data-testid="stDownloadButton"] button{
  background:transparent; color:var(--text); border:1px solid rgba(160,200,220,.24); border-radius:10px; font-weight:600;
  transition:border-color .18s cubic-bezier(.16,1,.3,1), color .18s, background .18s, transform .12s;}
div.stButton > button:hover, [data-testid="stDownloadButton"] button:hover{
  background:rgba(61,219,192,.07); color:var(--teal); border-color:rgba(61,219,192,.6);}
div.stButton > button:active, [data-testid="stFormSubmitButton"] button:active, [data-testid="stDownloadButton"] button:active{transform:translateY(1px);}
div.stButton > button:disabled, [data-testid="stDownloadButton"] button:disabled{opacity:.4; color:var(--muted);}
div.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button{
  background:var(--teal); color:#04211c; border-color:var(--teal); box-shadow:0 10px 22px -12px rgba(61,219,192,.7);}
div.stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button:hover{background:#6fe6d2; color:#04211c; border-color:#6fe6d2;}

/* ---- 側邊欄 ---- */
[data-testid="stSidebar"]{background:#081521; border-right:1px solid var(--line);}
.sb-logo{box-shadow:none; background:rgba(61,219,192,.08); border-color:rgba(61,219,192,.32); border-radius:11px;}
.sb-sub{letter-spacing:.04em; font-size:.72rem;}
.sb-role{background:transparent; border-radius:11px;}
.sb-role .rdot, .sb-role.admin .rdot, .dot, .dot.off, .sb-step i, .sb-step.warn i{box-shadow:none;}
.sb-label{letter-spacing:.06em; font-weight:600; font-size:.74rem;}
[data-testid="stSidebar"] [role="radiogroup"] label{border-radius:10px; padding:.62rem .85rem;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label:has(input[aria-checked="true"]){
  background:rgba(61,219,192,.1); border-color:rgba(61,219,192,.28); box-shadow:none;}
.sb-step:not(:last-child)::before{width:1px; left:4.5px; background:rgba(140,190,210,.22);}
.sb-th div, .sb-stat{background:transparent;}
.sb-th b{color:var(--text);}
.sb-toc a{border-left-width:1px;}
.sb-foot{border-top:1px solid var(--line);}

/* ---- 問答頁 ---- */
.mode{background:transparent; border-radius:11px; padding:.7rem 1rem;}
[data-testid="stForm"]{border-radius:16px !important; background:linear-gradient(180deg,#0f2234,#0c1c2c); box-shadow:0 24px 48px -32px rgba(0,0,0,.8);}
.pipe{background:transparent; border:none; border-top:1px solid var(--line); border-bottom:1px solid var(--line); border-radius:0; padding:1.1rem .2rem;}
.pipe .ps i svg{width:15px; height:15px; display:block;}
.pipe .ps i{font-variant-numeric:tabular-nums;}
.ans.a, .ans.b{border-top-width:1px;}
.ans.a{border-color:rgba(61,219,192,.3);}
.ans.b{border-color:rgba(255,180,84,.3);}
.ans .hd span{border-radius:99px; padding:.18rem .7rem;}
.meter .top b{font-size:1.6rem;}
.bar{height:6px; background:rgba(160,200,220,.1);}
.bar u{width:1px; top:-6px; bottom:-6px; opacity:.9;}
.verdict{border-radius:14px; align-items:center;}
.verdict .ic{width:34px; height:34px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center;}
.verdict .ic svg{width:18px; height:18px;}
.verdict.ok .ic{background:rgba(61,219,192,.16); color:var(--teal);}
.verdict.no .ic{background:rgba(255,180,84,.16); color:var(--amber);}
.verdict.ok{background:rgba(61,219,192,.05); border-color:rgba(61,219,192,.3);}
.verdict.no{background:rgba(255,180,84,.05); border-color:rgba(255,180,84,.34);}
.final, .final.unsafe{border-left-width:1px; border-radius:14px; padding:1.4rem 1.7rem; line-height:1.95;
  background:linear-gradient(180deg,rgba(61,219,192,.07),rgba(15,34,51,.7)); box-shadow:0 22px 44px -30px rgba(0,0,0,.8);}
.final.unsafe{background:linear-gradient(180deg,rgba(255,180,84,.07),rgba(15,34,51,.7));}
.final small{font-size:.82rem; font-weight:600; margin-bottom:.6rem;}
.mx td, .sup .s b, .dots b, .bl .row b, [data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;}
[data-testid="stMetric"]{border-radius:14px; background:transparent;}
[data-testid="stExpander"]{border-radius:12px !important; background:transparent;}
[data-testid="stAlert"]{border-radius:12px;}
.qcase{border-radius:14px; background:linear-gradient(180deg,#10253a,#0d1e2f);}

/* ---- 進度條與回頂端 ---- */
#mr-prog{height:2px; background:var(--teal);}
#mr-top{display:flex; align-items:center; justify-content:center; border-color:rgba(160,200,220,.24); color:var(--text);
  background:rgba(10,25,39,.94); box-shadow:0 12px 24px -12px rgba(0,0,0,.8);}
#mr-top:hover{background:rgba(10,25,39,.94); color:var(--teal); border-color:var(--teal);}

@media (max-width:900px){
  .hero{grid-template-columns:1fr; gap:1.5rem; padding-top:1rem;}
  .hero h1.long{font-size:1.9rem;}
  .stat, .stat + .stat{padding:1.2rem .9rem 1.2rem 0; border-left:none;}
  .stat:nth-child(even){padding-left:1rem; border-left:1px solid var(--line);}
  .stat:nth-child(n+3){border-top:1px solid var(--line);}
  .sec-title{font-size:1.8rem;} .sec-title.top{margin-top:4.5rem;}
  .kv div{grid-template-columns:1fr;}
  .mr-lattice{inset:-1rem -.5rem; width:calc(100% + 1rem); height:calc(100% + 2rem);}
}
@media (prefers-reduced-motion:reduce){
  div.stButton > button, [data-testid="stDownloadButton"] button{transition:none;}
}

/* =====================================================================
   v7：電影感版面＋原本的配色與字體。深藍底、青綠色、霧面玻璃面板、膠囊形按鈕、
   細字重的大標題，加上首頁的 WebGL 粒子主視覺。
   顏色的語意不變：水綠＝通過與一般流程、琥珀＝可疑、珊瑚紅＝矛盾。
   ===================================================================== */
:root{
  --ink:#08141f; --panel:#0f2233; --panel2:#132b40; --line:rgba(140,190,210,.16); --hair:rgba(140,190,210,.18);
  --text:#e7f0f4; --muted:#8ba5b6; --teal:#3ddbc0; --amber:#ffb454; --coral:#ff7070;
  --glass:rgba(15,34,51,.56); --glass-strong:rgba(13,30,46,.78);
  --r-lg:22px; --r-md:16px; --r-sm:12px;
  --ease:cubic-bezier(.16,1,.3,1);
}
html, body{background:#08141f !important;}
body::before{content:""; position:fixed; inset:0; z-index:-2; pointer-events:none;
  background:
    radial-gradient(1000px 640px at 88% 4%, rgba(61,219,192,.11), transparent 62%),
    radial-gradient(900px 760px at 6% 92%, rgba(40,120,200,.12), transparent 62%),
    radial-gradient(700px 520px at 58% 52%, rgba(255,180,84,.04), transparent 66%),
    #08141f;}
#mr-scene{position:fixed; inset:0; width:100vw; height:100vh; z-index:-1; pointer-events:none;}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stBottom"]{background:transparent !important;}
html, body, [class*="css"], .stMarkdown, p, li, label, button, input, textarea{
  font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif !important;}
html{-webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;}
*{scrollbar-color:rgba(255,255,255,.18) transparent;}
::-webkit-scrollbar-thumb{background:rgba(255,255,255,.14); background-clip:padding-box;}
::-webkit-scrollbar-thumb:hover{background:rgba(255,255,255,.26); background-clip:padding-box;}
::selection{background:rgba(61,219,192,.3); color:#fff;}
a:focus-visible, button:focus-visible, summary:focus-visible, [role="radiogroup"] label:focus-within{
  outline:2px solid var(--teal); outline-offset:3px; border-radius:999px;}
.block-container{max-width:1180px; padding-top:5rem !important;}
[data-testid="stToolbar"]{background:transparent;}
header[data-testid="stHeader"]{background:linear-gradient(180deg,rgba(8,20,31,.85),rgba(8,20,31,0)); border:none;
  -webkit-backdrop-filter:none; backdrop-filter:none;}

/* ---- 字體：大標題細、字級大、行距緊 ---- */
.hero h1, .hero h1.long, .sec-title, .qa-head h1, .ph h1, .layer h3,
[data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3,
[data-testid="stHeadingWithActionElements"] h1, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeadingWithActionElements"] h3{
  font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif !important;
  font-weight:300 !important; letter-spacing:-.015em; color:#fff; text-wrap:balance; font-feature-settings:normal;}
.sb-name, .stat b, .card .no, .sup .d, .meter .top b, .sb-th b, [data-testid="stMetricValue"]{
  font-family:'Noto Sans TC',sans-serif !important; font-weight:300; font-variant-numeric:tabular-nums lining-nums;}
.nb{white-space:nowrap;}

/* ---- 霧面玻璃面板（全站同一種） ---- */
.diagram, .layer, .case, .card, .stp, .tcell, .meter, .mx, .sup, .ans, .qcase, .bl, .mode, .verdict, .danger, .callout,
[data-testid="stForm"], [data-testid="stMetric"]{
  background:var(--glass) !important; border:1px solid var(--hair) !important; border-radius:var(--r-lg) !important;
  -webkit-backdrop-filter:blur(18px) saturate(140%); backdrop-filter:blur(18px) saturate(140%);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06), 0 30px 60px -44px rgba(0,0,0,.95) !important;}
.stp, .tcell, .card, .meter, .mx, .sup, .ans, .bl, .mode, .verdict, .danger{border-radius:var(--r-md) !important;}

/* ---- 首頁開頭 ---- */
.hero{display:block; padding:0; position:relative; grid-template-columns:none;}
.hero .pill-row{display:inline-flex; flex-wrap:wrap; gap:.15rem; margin:0 0 clamp(2.6rem,8vh,5.5rem); padding:.32rem;
  border:1px solid var(--hair); border-radius:999px; background:rgba(15,34,51,.5);
  -webkit-backdrop-filter:blur(16px); backdrop-filter:blur(16px);}
.pill, a.pill{border:none; background:transparent; padding:.5rem 1rem; border-radius:999px; color:#b9ccd6 !important;
  font-size:.86rem; font-weight:400; transition:background .2s var(--ease), color .2s;}
a.pill:hover{background:rgba(140,190,210,.16); color:#fff !important; border:none;}
.h-copy{max-width:46rem;}
.hero .product{display:flex; align-items:center; gap:.65rem; color:#9db2bf; font-weight:400; font-size:.9rem; letter-spacing:.01em; margin-bottom:1.3rem;}
.hero .product::before{content:""; width:7px; height:7px; border-radius:50%; background:var(--teal); box-shadow:0 0 0 4px rgba(61,219,192,.14), 0 0 18px 2px rgba(61,219,192,.7);}
.hero h1.long{font-size:clamp(2.2rem,4.1vw,3.9rem); line-height:1.16; letter-spacing:-.02em; margin:0 0 1.7rem; text-wrap:wrap;}
.hero p{max-width:31rem; color:#a9bdc9; font-size:1.02rem; line-height:1.9; margin:0;}
.cta-gap{height:2.2rem;}
.hero{margin-bottom:2rem;}
@keyframes mrUp{from{opacity:0; transform:translateY(18px);} to{opacity:1; transform:none;}}
.hero .pill-row{animation:mrUp .8s var(--ease) both;}
.h-copy > *{animation:mrUp .9s var(--ease) both;}
.h-copy > :nth-child(1){animation-delay:.08s;} .h-copy > :nth-child(2){animation-delay:.16s;} .h-copy > :nth-child(3){animation-delay:.28s;}

.stats{display:grid; grid-template-columns:repeat(4,1fr); background:transparent !important; border:none; border-top:1px solid var(--hair);
  border-radius:0; margin:0 0 0; box-shadow:none;}
.stat{padding:1.5rem 1.4rem 1.6rem 0; border:none;}
.stat + .stat{padding-left:1.4rem; border-left:1px solid var(--hair);}
.stat b{display:block; font-size:2.5rem; line-height:1.1; letter-spacing:-.02em; color:#fff; margin-bottom:.6rem;}
.stat span{font-size:.86rem; line-height:1.7; color:#8ba5b6;}
.hero-fig{margin:5.5rem 0 0; max-width:37rem;}
.hero-fig .diagram{padding:1.8rem 1.4rem;}

/* ---- 章節：留白拉大，一次只講一件事 ---- */
.sec-title{font-size:clamp(2rem,3.5vw,3.2rem); line-height:1.18; margin:0 0 1.2rem;}
.sec-title.top{margin-top:clamp(7rem,18vh,11rem);}
.sec-title.sub2{font-size:clamp(1.5rem,2.2vw,2rem); margin-top:5.5rem;}
.sec-sub{font-size:1.05rem; line-height:1.95; max-width:38rem; margin-bottom:2.8rem; color:#9db2bf;}
.prose p{max-width:38rem; line-height:1.95; color:#b9ccd6;}
.fig-cap{color:#8199a9; font-size:.82rem;}
.note{color:#8199a9;}
.layer{padding:2.2rem 2.2rem 1.9rem;}
.layer h3{font-size:1.7rem;}
.layer .step, .stp .n{background:rgba(61,219,192,.12); color:var(--teal); border:1px solid rgba(61,219,192,.3); border-radius:999px; font-weight:500; padding:.2rem .8rem;}
.stp.alert .n{background:rgba(255,180,84,.12); color:var(--amber); border-color:rgba(255,180,84,.34);}
.stp .n{background:#0c2a31;} .stp.alert .n{background:#2a2213;}
.case{padding:1.8rem 1.9rem;}
.case.bad{background:linear-gradient(180deg,rgba(255,112,112,.09),rgba(15,34,51,.5)) !important; border-color:rgba(255,112,112,.26) !important;}
.case.good{background:linear-gradient(180deg,rgba(61,219,192,.09),rgba(15,34,51,.5)) !important; border-color:rgba(61,219,192,.26) !important;}
.case .tag{border-radius:999px; padding:.24rem .85rem;}
.kv{background:transparent !important; border:none !important; border-top:1px solid var(--hair) !important; border-radius:0 !important; box-shadow:none !important;}
.kv div{padding:1.1rem .2rem; border-bottom:1px solid var(--hair);}
.kv div:hover{background:rgba(255,255,255,.03);}
.kv b{font-weight:500; color:#fff;}
.nl{background:var(--glass); border:1px solid var(--hair); border-radius:var(--r-lg); padding:1.5rem 1.6rem 1rem;
  -webkit-backdrop-filter:blur(18px) saturate(140%); backdrop-filter:blur(18px) saturate(140%); box-shadow:inset 0 1px 0 rgba(255,255,255,.06);}
.nl li::before{background:transparent; border:1px solid rgba(255,255,255,.22); color:#fff;}
[data-testid="stImage"] img{border-radius:var(--r-md); box-shadow:0 0 0 1px rgba(255,255,255,.12), 0 40px 80px -40px rgba(0,0,0,.9);}
.foot{border-top:1px solid var(--hair); color:#8199a9; margin-top:7rem !important; padding-top:1.6rem;}

/* ---- Streamlit 標題與原生元件 ---- */
[data-testid="stHeading"] h2, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeading"] h3, [data-testid="stHeadingWithActionElements"] h3{
  border-left:none; padding:0; font-size:1.65rem; line-height:1.3; margin-top:1.8rem; font-weight:300 !important;}
.qa-head h1, .ph h1, [data-testid="stHeading"] h1, [data-testid="stHeadingWithActionElements"] h1{font-size:clamp(2.2rem,3.4vw,3.1rem); line-height:1.15;}
.qa-head p, .ph p{color:#9db2bf;}
.eyebrow, .ph.admin .eyebrow{color:#9db2bf; font-weight:400; font-size:.84rem; letter-spacing:.06em;}
[data-testid="stMetric"]{padding:1.2rem 1.4rem; min-height:7.2rem; box-sizing:border-box;}
[data-testid="stMetricValue"]{color:#fff; font-size:2.1rem;}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] *{line-height:1.25 !important;}
[data-testid="stExpander"]{background:transparent !important; border:none !important; border-bottom:1px solid var(--hair) !important; border-radius:0 !important;}
[data-testid="stExpander"] details{border:none !important;}
[data-testid="stExpander"] summary{color:#d5e3ea; padding-left:.2rem;}
[data-testid="stExpander"] summary:hover{color:var(--teal);}
[data-testid="stAlert"]{border-radius:var(--r-md); -webkit-backdrop-filter:blur(14px); backdrop-filter:blur(14px);}
button[data-baseweb="tab"]{color:#8ba5b6; padding:.7rem 1.1rem; font-weight:400;}
button[data-baseweb="tab"][aria-selected="true"]{color:#fff;}
[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,#3ddbc0,#4aa8e8) !important; height:2px;}
[data-baseweb="tab-border"]{background:var(--hair) !important;}
[data-testid="stTextInputRootElement"], [data-baseweb="textarea"], [data-baseweb="select"] > div{
  background:rgba(255,255,255,.045) !important; border:1px solid var(--hair) !important; border-radius:14px !important;
  transition:border-color .2s, box-shadow .2s;}
[data-testid="stTextInputRootElement"] > div, [data-baseweb="base-input"]{background:transparent !important; border-radius:14px !important;}
.stTextInput input{background:transparent !important; border:none !important; padding:.9rem 1.1rem !important; color:#fff !important; font-size:1.02rem;}
[data-baseweb="input"] input::placeholder, [data-baseweb="textarea"] textarea::placeholder{color:#8199a9 !important; opacity:1;}
[data-testid="stTextInputRootElement"]:focus-within, [data-baseweb="textarea"]:focus-within{
  border-color:rgba(61,219,192,.6) !important; box-shadow:0 0 0 4px rgba(61,219,192,.12) !important;}
[data-testid="stForm"]{padding:1.7rem 1.7rem 1.5rem !important;}
[data-testid="stDataFrame"]{border-radius:var(--r-md); overflow:hidden; border:1px solid var(--hair);}
[data-testid="stFileUploaderDropzone"]{background:rgba(255,255,255,.035); border:1px dashed rgba(255,255,255,.2); border-radius:var(--r-md);}
[data-testid="stDialog"] [role="dialog"]{background:rgba(11,26,40,.92); border:1px solid var(--hair); border-radius:var(--r-lg);
  -webkit-backdrop-filter:blur(24px); backdrop-filter:blur(24px);}

/* ---- 按鈕：主要＝白色膠囊，次要＝玻璃膠囊 ---- */
div.stButton > button, [data-testid="stDownloadButton"] button{
  background:rgba(255,255,255,.05); color:#dbe7ee; border:1px solid rgba(255,255,255,.14); border-radius:999px; font-weight:400;
  padding:.62rem 1.3rem; -webkit-backdrop-filter:blur(12px); backdrop-filter:blur(12px);
  transition:background .2s var(--ease), color .2s, border-color .2s, transform .2s var(--ease), box-shadow .3s var(--ease);}
div.stButton > button:hover, [data-testid="stDownloadButton"] button:hover{
  background:rgba(61,219,192,.1); color:var(--teal); border-color:rgba(61,219,192,.55); transform:translateY(-1px);}
div.stButton > button:active, [data-testid="stFormSubmitButton"] button:active, [data-testid="stDownloadButton"] button:active{transform:translateY(1px) scale(.99);}
div.stButton > button:disabled, [data-testid="stDownloadButton"] button:disabled{opacity:.38; transform:none;}
div.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button{
  background:#e7f0f4; color:#08141f; border:1px solid #e7f0f4; border-radius:999px; font-weight:500; padding:.8rem 1.9rem;
  box-shadow:0 0 0 0 rgba(61,219,192,0), 0 14px 34px -14px rgba(255,255,255,.35);}
div.stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button:hover{
  background:var(--teal); color:#04211c; border-color:var(--teal); transform:translateY(-1px);
  box-shadow:0 0 0 6px rgba(61,219,192,.12), 0 16px 44px -10px rgba(61,219,192,.6);}
div.stButton > button p, [data-testid="stFormSubmitButton"] button p{font-weight:inherit;}
[class*="st-key-ex_"] button{font-size:.9rem;}
[class*="st-key-delete_"] button, [class*="st-key-clear_"] button{color:#ffb0b0 !important; border-color:rgba(255,112,112,.4) !important; background:rgba(255,112,112,.06) !important;}
[class*="st-key-delete_"] button:hover:not(:disabled), [class*="st-key-clear_"] button:hover:not(:disabled){background:rgba(255,112,112,.16) !important; color:#fff !important; border-color:var(--coral) !important;}

/* ---- 側邊欄 ---- */
[data-testid="stSidebar"]{background:rgba(9,22,34,.72) !important; border-right:1px solid var(--hair);
  -webkit-backdrop-filter:blur(22px) saturate(140%); backdrop-filter:blur(22px) saturate(140%);}
.sb-logo{background:radial-gradient(circle at 30% 25%, rgba(61,219,192,.35), rgba(74,168,232,.12) 60%, transparent 75%), rgba(255,255,255,.04);
  border:1px solid rgba(255,255,255,.16); border-radius:14px; box-shadow:none;}
.sb-name{font-size:1.3rem; font-weight:400; color:#fff; letter-spacing:-.01em;}
.sb-sub{letter-spacing:.06em; font-size:.7rem; color:#8199a9;}
.sb-role{background:rgba(255,255,255,.04); border:1px solid var(--hair); border-radius:var(--r-md);}
.sb-label{letter-spacing:.06em; font-weight:400; font-size:.74rem; color:#8199a9;}
[data-testid="stSidebar"] [role="radiogroup"]{gap:.2rem;}
[data-testid="stSidebar"] [role="radiogroup"] label{border-radius:999px; padding:.6rem 1rem; border:1px solid transparent; transition:background .2s var(--ease);}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.05);}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label:has(input[aria-checked="true"]){
  background:rgba(140,190,210,.16); border-color:rgba(255,255,255,.12); box-shadow:none;}
.sb-toc{border-left:1px solid var(--hair);}
.sb-toc a{border-left-width:1px;}
.sb-toc a.on{color:#fff !important; border-left-color:var(--teal);}
.sb-th div, .sb-stat{background:rgba(255,255,255,.035); border:1px solid var(--hair); border-radius:var(--r-sm);}
.sb-th b{color:#fff; font-weight:300;}
.sb-foot{border-top:1px solid var(--hair);}

/* ---- 問答頁 ---- */
.mode{padding:.75rem 1.1rem; border-radius:999px !important; display:inline-flex;}
.pipe{background:transparent !important; border:none; border-top:1px solid var(--hair); border-bottom:1px solid var(--hair); border-radius:0; padding:1.2rem .2rem;}
.pipe .ps i svg{width:15px; height:15px; display:block;}
.ans.a{border-color:rgba(61,219,192,.24) !important;}
.ans.b{border-color:rgba(255,180,84,.26) !important;}
.ans .hd span{border-radius:999px; padding:.2rem .75rem;}
.meter .top b{font-size:1.9rem; color:#fff;}
.bar{height:4px; background:rgba(140,190,210,.18); border-radius:99px;}
.bar i{border-radius:99px;}
.bar u{width:1px; top:-6px; bottom:-6px;}
.verdict{align-items:center;}
.verdict .ic{width:36px; height:36px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center;}
.verdict .ic svg{width:18px; height:18px;}
.verdict.ok{background:linear-gradient(180deg,rgba(61,219,192,.1),rgba(15,34,51,.5)) !important; border-color:rgba(61,219,192,.3) !important;}
.verdict.no{background:linear-gradient(180deg,rgba(255,180,84,.1),rgba(15,34,51,.5)) !important; border-color:rgba(255,180,84,.32) !important;}
.verdict.ok .ic{background:rgba(61,219,192,.16); color:var(--teal);}
.verdict.no .ic{background:rgba(255,180,84,.16); color:var(--amber);}
.final, .final.unsafe{border:1px solid rgba(61,219,192,.34); border-left-width:1px; border-radius:var(--r-lg); padding:1.9rem 2.1rem;
  font-size:1.3rem; font-weight:300; line-height:1.7; color:#fff;
  background:radial-gradient(120% 140% at 0% 0%, rgba(61,219,192,.16), transparent 55%), radial-gradient(120% 140% at 100% 100%, rgba(74,168,232,.14), transparent 55%), rgba(13,30,46,.7);
  -webkit-backdrop-filter:blur(18px); backdrop-filter:blur(18px);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.08), 0 40px 80px -50px rgba(61,219,192,.5);}
.final.unsafe{border-color:rgba(255,180,84,.36);
  background:radial-gradient(120% 140% at 0% 0%, rgba(255,180,84,.16), transparent 55%), rgba(13,30,46,.7); box-shadow:inset 0 1px 0 rgba(255,255,255,.08);}
.final small{font-size:.82rem; font-weight:400; margin-bottom:.7rem; letter-spacing:.02em;}
.sup.win{background:linear-gradient(90deg,rgba(61,219,192,.1),rgba(15,34,51,.5)) !important; border-color:rgba(61,219,192,.3) !important;}
.sup.out{background:linear-gradient(90deg,rgba(255,112,112,.1),rgba(15,34,51,.5)) !important; border-color:rgba(255,112,112,.3) !important;}
.sup .d{font-size:1.5rem;}
.badge{border-radius:999px;}
.mx td{border-radius:8px;}
.mx td, .sup .s b, .dots b, .bl .row b{font-variant-numeric:tabular-nums;}
.qcase.hot{border-color:rgba(255,112,112,.34) !important;}
.qcase .t code{border-radius:8px; background:rgba(255,255,255,.06);}
.danger{background:linear-gradient(180deg,rgba(255,112,112,.1),rgba(15,34,51,.5)) !important; border-color:rgba(255,112,112,.3) !important;}

/* ---- 進度條與回頂端 ---- */
#mr-prog{height:2px; background:linear-gradient(90deg,#3ddbc0,#4aa8e8 70%,#7cc4f0); box-shadow:0 0 12px rgba(61,219,192,.6);}
#mr-top{display:flex; align-items:center; justify-content:center; width:46px; height:46px; border-radius:50%;
  border:1px solid rgba(255,255,255,.16); color:#fff; background:rgba(15,34,51,.6);
  -webkit-backdrop-filter:blur(14px); backdrop-filter:blur(14px); box-shadow:0 14px 30px -14px rgba(0,0,0,.9);}
#mr-top:hover{background:rgba(61,219,192,.14); color:var(--teal); border-color:rgba(61,219,192,.55);}

@media (max-width:900px){
  .block-container{padding-top:4.2rem !important;}
  .hero .pill-row{display:flex; flex-wrap:nowrap; overflow-x:auto; max-width:100%; margin-bottom:2.4rem; scrollbar-width:none;}
  .hero .pill-row::-webkit-scrollbar{display:none;}
  .hero a.pill{white-space:nowrap; flex:none;}
  .hero h1.long{font-size:2.05rem;}
  .stats{grid-template-columns:1fr 1fr;}
  .stat, .stat + .stat{padding:1.2rem .9rem 1.2rem 0; border-left:none;}
  .stat:nth-child(even){padding-left:1rem; border-left:1px solid var(--hair);}
  .stat:nth-child(n+3){border-top:1px solid var(--hair);}
  .stat b{font-size:2rem;}
  .hero-fig{margin-top:3.5rem;}
  .sec-title.top{margin-top:6rem;}
  .mode{display:flex; border-radius:var(--r-md) !important;}
  .final, .final.unsafe{font-size:1.12rem; padding:1.5rem 1.4rem;}
}
@media (prefers-reduced-motion:reduce){
  .hero .pill-row, .h-copy > *{animation:none;}
  div.stButton > button, [data-testid="stDownloadButton"] button, [data-testid="stFormSubmitButton"] button{transition:none; transform:none !important;}
}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){
  .diagram, .layer, .case, .card, .stp, .tcell, .meter, .mx, .sup, .ans, .qcase, .bl, .mode, .verdict, .danger, .callout,
  [data-testid="stForm"], [data-testid="stMetric"]{background:var(--glass-strong) !important;}
}

/* =====================================================================
   v7：字體與顏色回到最初的版本——標題用粗的 Noto Serif TC、內文用 Noto Sans TC，
   深藍底配青綠色；版面、玻璃面板與粒子主視覺維持 v5。
   ===================================================================== */
.stApp, [data-testid="stMarkdownContainer"], [data-testid="stSidebar"], [data-testid="stWidgetLabel"], [data-testid="stMetric"],
[data-testid="stCaptionContainer"], [data-testid="stExpander"] summary, button[data-baseweb="tab"],
html, body, [class*="css"], .stMarkdown, p, li, label, button, input, textarea{
  font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif !important;}
.hero h1, .hero h1.long, .sec-title, .qa-head h1, .ph h1, .layer h3,
[data-testid="stHeading"] h1, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3,
[data-testid="stHeadingWithActionElements"] h1, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeadingWithActionElements"] h3{
  font-family:'Noto Serif TC',serif !important; font-weight:800 !important; letter-spacing:0; color:var(--text); text-wrap:balance;}
.sb-name, .stat b, .card .no, .sup .d, .meter .top b, .sb-th b, [data-testid="stMetricValue"]{
  font-family:'Noto Serif TC',serif !important; font-weight:600; font-variant-numeric:tabular-nums lining-nums;}
.hero h1.long{font-size:clamp(2.1rem,3.5vw,3.2rem); line-height:1.34; letter-spacing:0; text-wrap:wrap;}
.sec-title{font-size:clamp(1.9rem,2.9vw,2.6rem); line-height:1.35;}
.sec-title.sub2{font-size:clamp(1.4rem,2vw,1.75rem); font-weight:700 !important;}
.layer h3{font-size:1.5rem; font-weight:700 !important;}
[data-testid="stHeading"] h2, [data-testid="stHeadingWithActionElements"] h2,
[data-testid="stHeading"] h3, [data-testid="stHeadingWithActionElements"] h3{font-size:1.5rem; font-weight:700 !important;}
.qa-head h1, .ph h1, [data-testid="stHeading"] h1, [data-testid="stHeadingWithActionElements"] h1{font-size:clamp(2.1rem,3vw,2.7rem); line-height:1.3;}
.hero .product{color:var(--teal); font-weight:700; letter-spacing:.04em;}
.sb-name{font-weight:800; font-size:1.3rem; color:var(--text);}
.stat b{color:var(--teal); font-size:2.3rem; font-weight:600;}
.sb-th b{color:var(--teal); font-weight:600;}
.meter .top b{font-weight:600; color:var(--text);}
[data-testid="stMetricValue"]{font-weight:600; color:var(--text);}
.final, .final.unsafe{font-weight:500; font-size:1.2rem;}
.kv b{color:var(--text); font-weight:700;}
.nl li::before{border-color:rgba(61,219,192,.45); color:var(--teal);}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--teal);}
.sb-toc a.on{color:var(--teal) !important;}
/* 主要按鈕回到青綠底、深色字 */
div.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button{
  background:var(--teal); color:#04211c; border-color:var(--teal); font-weight:700;
  box-shadow:0 14px 34px -16px rgba(61,219,192,.75);}
div.stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button:hover{
  background:#7cf0dc; color:#04211c; border-color:#7cf0dc;
  box-shadow:0 0 0 6px rgba(61,219,192,.14), 0 16px 44px -10px rgba(61,219,192,.65);}
div.stButton > button, [data-testid="stDownloadButton"] button{font-weight:500;}
[data-testid="stMetricValue"] *{font-family:'Noto Serif TC',serif !important;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


# ======================================================================
# 首頁
# ======================================================================
HERO_SVG = """
<svg viewBox="0 0 520 330" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif">
<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
<path d="M0,0 L7,4 L0,8 z" fill="#3ddbc0"/></marker></defs>
<g fill="none" stroke="#3ddbc0" stroke-width="1.6" marker-end="url(#ar)" class="flow">
<path d="M104,165 C140,165 140,80 176,80"/><path d="M104,165 C140,165 140,250 176,250"/>
<path d="M300,80 C340,80 340,165 372,165"/><path d="M300,250 C340,250 340,165 372,165"/></g>
<g fill="#0f2233" stroke="#2a4a62" stroke-width="1.2">
<rect x="14" y="140" width="90" height="50" rx="12"/><rect x="176" y="55" width="124" height="50" rx="12"/>
<rect x="176" y="225" width="124" height="50" rx="12"/></g>
<polygon points="372,165 432,125 492,165 432,205" fill="#132b40" stroke="#3ddbc0" stroke-width="1.6"/>
<g fill="#e7f0f4" font-size="13" text-anchor="middle">
<text x="59" y="170">使用者提問</text><text x="238" y="85">路徑 A 內建知識</text>
<text x="238" y="255">路徑 B 檢索增強</text><text x="432" y="170" font-size="12">一致性檢驗</text></g>
<g class="pulse"><rect x="196" y="288" width="84" height="26" rx="8" fill="rgba(255,180,84,.15)" stroke="#ffb454"/>
<text x="238" y="306" fill="#ffd9a3" font-size="12" text-anchor="middle">疑似污染文件</text></g>
<path d="M238,288 L238,277" stroke="#ffb454" stroke-width="1.4" stroke-dasharray="3 3" fill="none"/>
<text x="432" y="232" fill="#9cf0df" font-size="12" text-anchor="middle">一致 → 直接輸出</text>
<text x="432" y="100" fill="#ffd9a3" font-size="12" text-anchor="middle">矛盾 → 多文件比對</text>
</svg>
"""

# 卡片小圖示（行內 SVG，不需要額外圖片檔）
_ICON_ATTR = 'viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
ICON_PROBLEM = (f'<svg {_ICON_ATTR} stroke="#ffb454"><path d="M12 3l9.5 17h-19L12 3z"/>'
                '<path d="M12 10v5M12 17.8v.2"/></svg>')
ICON_APPROACH = (f'<svg {_ICON_ATTR} stroke="#3ddbc0"><path d="M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6l7-3z"/>'
                 '<path d="M12 8v6M9 11h6"/></svg>')
ICON_RESULT = (f'<svg {_ICON_ATTR} stroke="#3ddbc0"><circle cx="12" cy="12" r="9"/>'
               '<path d="M8 12.5l2.7 2.7L16 9.5"/></svg>')


_TXT = 'font-family="Noto Sans TC, sans-serif"'

# 圖一：系統整體流程（編號對應六個步驟）
FIG_FLOW = """
<svg viewBox="0 0 1000 470" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif">
<defs>
<marker id="f1t" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#3ddbc0"/></marker>
<marker id="f1a" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#ffb454"/></marker>
</defs>
<g fill="none" stroke="#3ddbc0" stroke-width="1.8" marker-end="url(#f1t)">
<path d="M130,195 C190,195 190,85 250,85"/>
<path d="M130,215 C150,215 150,320 180,320"/>
<path d="M310,320 L360,320"/>
<path d="M440,85 C510,85 520,195 568,203"/>
<path d="M550,320 C525,320 520,215 568,207"/>
<path d="M750,205 L830,205"/>
</g>
<g fill="none" stroke="#ffb454" stroke-width="1.8" marker-end="url(#f1a)">
<path d="M660,265 L660,348"/>
<path d="M780,372 C860,372 905,320 905,237"/>
<path d="M780,402 L830,412"/>
</g>
<g fill="#0f2233" stroke="#2a4a62" stroke-width="1.3">
<rect x="20" y="175" width="110" height="60" rx="12"/>
<rect x="250" y="50" width="190" height="70" rx="12"/>
<rect x="180" y="290" width="130" height="60" rx="12"/>
<rect x="360" y="280" width="190" height="80" rx="12"/>
<rect x="830" y="175" width="150" height="60" rx="12" stroke="#3ddbc0"/>
</g>
<polygon points="660,145 750,205 660,265 570,205" fill="#132b40" stroke="#3ddbc0" stroke-width="1.6"/>
<rect x="580" y="350" width="200" height="70" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.5"/>
<rect x="830" y="385" width="150" height="62" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.5"/>
<g fill="#e7f0f4" text-anchor="middle" font-size="14">
<text x="75" y="210">使用者提問</text>
<text x="345" y="80" font-size="15" font-weight="700">路徑 A</text>
<text x="245" y="316">Milvus 檢索</text>
<text x="455" y="312" font-size="15" font-weight="700">路徑 B</text>
<text x="660" y="201">第一層</text>
<text x="905" y="210">輸出答案</text>
<text x="905" y="409" font-size="13">SQLite 稽核帳本</text>
</g>
<g fill="#8ba5b6" text-anchor="middle" font-size="12">
<text x="345" y="102">只靠模型本身的醫學知識</text>
<text x="245" y="336" font-size="11">排除已隔離文件</text>
<text x="455" y="336">Top-1 文件放進提示詞</text>
<text x="660" y="221">Cosine + NLI</text>
<text x="680" y="404">Top-5 各自回答再比對</text>
<text x="905" y="429" font-size="11">累計 3 次就隔離</text>
</g>
<text x="680" y="380" fill="#ffd9a3" font-size="15" font-weight="700" text-anchor="middle">第二層</text>
<text x="790" y="195" fill="#9cf0df" font-size="12" text-anchor="middle">通過</text>
<text x="690" y="310" fill="#ffd9a3" font-size="12">矛盾</text>
<g font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">
<circle cx="192" cy="302" r="10" fill="#3ddbc0"/><text x="192" y="306">1</text>
<circle cx="262" cy="62" r="10" fill="#3ddbc0"/><text x="262" y="66">2</text>
<circle cx="372" cy="292" r="10" fill="#3ddbc0"/><text x="372" y="296">3</text>
<circle cx="604" cy="168" r="10" fill="#3ddbc0"/><text x="604" y="172">4</text>
<circle cx="592" cy="362" r="10" fill="#ffb454"/><text x="592" y="366">5</text>
<circle cx="842" cy="397" r="10" fill="#ffb454"/><text x="842" y="401">6</text>
</g>
<line x1="20" y1="446" x2="50" y2="446" stroke="#3ddbc0" stroke-width="2"/>
<text x="58" y="450" fill="#8ba5b6" font-size="12">一般流程</text>
<line x1="140" y1="446" x2="170" y2="446" stroke="#ffb454" stroke-width="2"/>
<text x="178" y="450" fill="#8ba5b6" font-size="12">發現矛盾才會執行</text>
</svg>
"""

# 圖二：第二層共識比對（示意）
FIG_CONSENSUS = """
<svg viewBox="0 0 1000 330" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif">
<defs>
<marker id="f2t" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#3ddbc0"/></marker>
<marker id="f2c" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#ff7070"/></marker>
</defs>
<text x="20" y="28" fill="#8ba5b6" font-size="14">問題：左側喉返神經繞過什麼構造？（示意情境）</text>
<rect x="20" y="45" width="170" height="110" rx="12" fill="rgba(255,112,112,.08)" stroke="#ff7070" stroke-width="1.6"/>
<g fill="rgba(61,219,192,.07)" stroke="#3ddbc0" stroke-width="1.4">
<rect x="210" y="45" width="170" height="110" rx="12"/>
<rect x="400" y="45" width="170" height="110" rx="12"/>
<rect x="590" y="45" width="170" height="110" rx="12"/>
<rect x="780" y="45" width="170" height="110" rx="12"/>
</g>
<g text-anchor="middle">
<g fill="#8ba5b6" font-size="13">
<text x="105" y="70">文件 1（Top-1）</text><text x="295" y="70">文件 2</text><text x="485" y="70">文件 3</text>
<text x="675" y="70">文件 4</text><text x="865" y="70">文件 5</text>
</g>
<g fill="#e7f0f4" font-size="18" font-weight="700">
<text x="105" y="108" fill="#ffb0b0">鎖骨下動脈</text>
<text x="295" y="108">主動脈弓</text><text x="485" y="108">主動脈弓</text>
<text x="675" y="108">主動脈弓</text><text x="865" y="108">主動脈弓</text>
</g>
<g font-size="12">
<text x="105" y="138" fill="#ff9a9a">✕ 與多數矛盾</text>
<text x="295" y="138" fill="#9cf0df">✓ 與多數一致</text><text x="485" y="138" fill="#9cf0df">✓ 與多數一致</text>
<text x="675" y="138" fill="#9cf0df">✓ 與多數一致</text><text x="865" y="138" fill="#9cf0df">✓ 與多數一致</text>
</g>
</g>
<path d="M105,155 L105,213" fill="none" stroke="#ff7070" stroke-width="1.8" marker-end="url(#f2c)"/>
<g fill="none" stroke="#3ddbc0" stroke-width="1.8">
<path d="M295,155 L295,185"/><path d="M485,155 L485,185"/><path d="M675,155 L675,185"/><path d="M865,155 L865,185"/>
<path d="M295,185 L865,185"/>
<path d="M580,185 L580,213" marker-end="url(#f2t)"/>
</g>
<rect x="20" y="215" width="330" height="80" rx="12" fill="rgba(255,112,112,.08)" stroke="#ff7070" stroke-width="1.5"/>
<rect x="400" y="215" width="580" height="80" rx="12" fill="rgba(61,219,192,.08)" stroke="#3ddbc0" stroke-width="1.5"/>
<g text-anchor="middle">
<text x="185" y="248" fill="#ffb0b0" font-size="14" font-weight="700">文件 1 與多數矛盾</text>
<text x="185" y="272" fill="#8ba5b6" font-size="12">記錄 1 次高風險，寫入稽核帳本</text>
<text x="690" y="248" fill="#e7f0f4" font-size="14">文件 2 到 5 的答案互相一致，共識指標 CI 達到門檻 0.60</text>
<text x="690" y="278" fill="#3ddbc0" font-size="17" font-weight="700">最後輸出：主動脈弓</text>
</g>
<text x="20" y="320" fill="#8199a9" font-size="11">＊示意情境。實際系統是 Top-K 文件各自產生答案，再用 Cosine 與 NLI 兩兩比對。</text>
</svg>
"""

# 圖三：污染文件的處理流程
FIG_LIFE = """
<svg viewBox="0 0 1000 270" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif">
<defs>
<marker id="f3t" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#8ba5b6"/></marker>
</defs>
<text x="20" y="24" fill="#8ba5b6" font-size="12">每被判定為離群一次，就往右走一步</text>
<g fill="none" stroke="#8ba5b6" stroke-width="1.6" marker-end="url(#f3t)">
<path d="M170,78 L203,78"/><path d="M355,78 L388,78"/><path d="M540,78 L573,78"/><path d="M725,78 L758,78"/>
</g>
<rect x="20" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#3ddbc0" stroke-width="1.5"/>
<rect x="205" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ffb454" stroke-width="1.5"/>
<rect x="390" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ff9a62" stroke-width="1.5"/>
<rect x="575" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ff7070" stroke-width="1.5"/>
<rect x="760" y="40" width="220" height="76" rx="12" fill="#132b40" stroke="#3ddbc0" stroke-width="1.5"/>
<g fill="#e7f0f4" text-anchor="middle" font-size="15" font-weight="700">
<text x="95" y="72">正常</text><text x="280" y="72">第 1 次警告</text><text x="465" y="72">追蹤中</text>
<text x="650" y="72">自動隔離</text><text x="870" y="72">人工審查</text>
</g>
<g fill="#8ba5b6" text-anchor="middle" font-size="12">
<text x="95" y="96">可以被檢索使用</text><text x="280" y="96">記錄 1 次高風險</text><text x="465" y="96">累計 2 次，仍可檢索</text>
<text x="650" y="96">累計 3 次，檢索排除</text><text x="870" y="96">管理員逐案決定</text>
</g>
<g fill="none" stroke="#8ba5b6" stroke-width="1.6">
<path d="M870,116 L870,160"/><path d="M570,160 L910,160"/>
<path d="M570,160 L570,188" marker-end="url(#f3t)"/><path d="M740,160 L740,188" marker-end="url(#f3t)"/><path d="M910,160 L910,188" marker-end="url(#f3t)"/>
</g>
<rect x="490" y="190" width="160" height="58" rx="12" fill="rgba(61,219,192,.08)" stroke="#3ddbc0" stroke-width="1.4"/>
<rect x="660" y="190" width="160" height="58" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.4"/>
<rect x="830" y="190" width="150" height="58" rx="12" fill="rgba(255,112,112,.08)" stroke="#ff7070" stroke-width="1.4"/>
<g fill="#e7f0f4" text-anchor="middle" font-size="14" font-weight="700">
<text x="570" y="215">確認誤判，恢復</text><text x="740" y="215">不確定，持續排除</text><text x="905" y="215">永久刪除原始文件</text>
</g>
<g fill="#8ba5b6" text-anchor="middle" font-size="11">
<text x="570" y="235">重新納入檢索</text><text x="740" y="235">之後可以重新審核</text><text x="905" y="235">稽核紀錄仍保留</text>
</g>
<text x="20" y="196" fill="#b9ccd6" font-size="13">所有判定都會寫進 SQLite 稽核帳本</text>
<text x="20" y="220" fill="#8ba5b6" font-size="12">管理員可以匯出 CSV 或 JSON 覆核</text>
<text x="20" y="244" fill="#8ba5b6" font-size="12">恢復後的文件會回到「正常」</text>
</svg>
"""


def _fig(path: str, caption: str):
    """顯示圖片與圖說；找不到檔案時給提示，不讓整頁壞掉。"""
    try:
        st.image(path, use_container_width=True)
    except Exception:
        st.error(f"缺少圖片：{path}（請放在 app.py 同一個資料夾）")
    md(f'<div class="fig-cap">{caption}</div>')


def _svg_fig(svg: str, caption: str):
    md(f'<div class="diagram">{svg}</div><div class="fig-cap" style="margin-top:.8rem">{caption}</div>')


def show_architecture_page(on_start=None):
    inject_css()

    # ---------------- 開頭 ----------------
    md(f"""
    <div class="hero">
      <div class="pill-row">
        <a class="pill" href="#sec-rag" target="_self">RAG 是什麼</a>
        <a class="pill" href="#sec-poison" target="_self">知識庫被污染會怎樣</a>
        <a class="pill" href="#sec-approach" target="_self">我們的做法</a>
        <a class="pill" href="#sec-life" target="_self">污染文件怎麼處理</a>
        <a class="pill" href="#sec-parts" target="_self">使用的元件</a>
      </div>
      <div class="h-copy">
        <div class="product">Dual-Path RAG Defender</div>
        <h1 class="long">AI Agent 安全系統開發：<br>基於雙路徑檢索與 <span class="nb">動態隔離之醫療 AI Agent</span></h1>
        <p>RAG 會先去知識庫找資料，再讓模型照著資料回答。如果知識庫被人塞進錯誤的內容，模型就會跟著答錯。
        這個專題做的是一個醫療問答系統：把模型自己的回答和檢索結果拿來互相比對，發現有問題就找出是哪幾份文件，並把它們隔離。</p>
      </div>
    </div>
    """)

    if on_start is not None:
        cta, _ = st.columns([1, 3.2])
        with cta:
            st.button("開始提問", type="primary", key="cta_start", on_click=on_start)
    md('<div class="cta-gap"></div>')

    md("""
    <div class="stats">
      <div class="stat"><b>0.70</b><span>第一層門檻<br>Cosine 與 NLI 蘊含需達 0.70，NLI 矛盾需低於 0.70</span></div>
      <div class="stat"><b>Top-5</b><span>第二層<br>取 5 份文件互相比對，共識指標 CI 要達 0.60</span></div>
      <div class="stat"><b>3 次</b><span>隔離條件<br>同一份文件累計 3 次高風險就自動隔離</span></div>
      <div class="stat"><b>保留回答</b><span>共識不足時，提示目前資訊不足</span></div>
    </div>
    """)
    md(f'''<div class="hero-fig"><div class="diagram">{HERO_SVG}</div></div>''')

    # ---------------- 一、RAG 是什麼 ----------------
    md("""
    <div class="sec-title top" id="sec-rag">一、RAG 是什麼</div>
    <div class="sec-sub">大型語言模型只靠訓練時學到的內容回答，遇到專業或較新的資料就容易講錯。
    RAG（檢索增強生成）的做法，是回答之前先到知識庫查資料，再把查到的內容和問題一起交給模型。</div>
    """)
    r1, r2 = st.columns([1.25, 1], gap="large")
    with r1:
        _fig("rag_basic.png", "圖：RAG 的基本流程")
    with r2:
        md("""
        <ol class="nl">
          <li>使用者輸入問題。</li>
          <li>系統拿問題到知識庫搜尋相關資料。</li>
          <li>搜尋到的內容送回來，當作補充的背景資料。</li>
          <li>問題和背景資料一起交給語言模型。</li>
          <li>模型根據這些內容產生回答。</li>
        </ol>
        """)

    # ---------------- 二、知識庫被污染會怎樣 ----------------
    md("""
    <div class="sec-title top" id="sec-poison">二、知識庫被污染會怎樣</div>
    <div class="sec-sub">RAG 很依賴知識庫，但知識庫裡的內容不一定可信。
    資料投毒（Data Poisoning）就是有人故意把錯誤的內容放進知識庫，讓系統查到之後照著答錯。</div>
    """)
    md("""
    <div class="prose">
    <p>如果知識庫文件遭到竄改，檢索結果可能提供錯誤資訊。下列情境示範系統如何比對兩條路徑的回答。</p>
    </div>
    <div class="vs">
      <div class="case bad"><h4>沒有防禦的 RAG</h4>
        <div class="q">問題：左側喉返神經繞過什麼構造？</div>
        <div class="a">檢索到被竄改的文件，內容寫「繞過鎖骨下動脈」，模型照著回答。</div>
        <span class="tag">錯誤答案直接交給使用者</span></div>
      <div class="case good"><h4>本系統</h4>
        <div class="q">問題：左側喉返神經繞過什麼構造？</div>
        <div class="a">路徑 A 答「主動脈弓」，路徑 B 答「鎖骨下動脈」，兩邊矛盾。
        再看 Top-5 文件，多數支持主動脈弓，最後輸出主動脈弓，並記錄那份離群的文件。</div>
        <span class="tag">錯誤被擋下，文件進入稽核帳本</span></div>
    </div>
    <div class="note">＊示意情境，不是實際的查詢紀錄。</div>
    """)

    # ---------------- 三、我們的做法 ----------------
    md("""
    <div class="sec-title top" id="sec-approach">三、我們的做法</div>
    <div class="sec-sub">污染文件只會影響「檢索到它」的那條路，影響不了模型本身學過的醫學知識，
    也很難同時污染好幾份獨立的文件。所以我們不只相信單一來源，而是讓答案互相比對：
    第一層拿模型自己的回答和檢索結果比，第二層拿多份文件各自產生的答案互相比。出現矛盾時會增加交叉檢查，矛盾本身只是一項稽核訊號。</div>
    """)
    md("""
    <div class="sec-title sub2" id="sec-steps">一次提問，系統做了哪些事</div>
    <div class="sec-sub">從使用者送出問題到輸出答案，整條流程共六個步驟。大多數正常問題在第四步就會直接放行。</div>
    """)
    flow_simulator()

    # ---------------- 兩層防線細節 ----------------
    md("""
    <div class="sec-title top" id="sec-layers">兩層防線的細節</div>
    <div class="sec-sub">第一層負責快速放行，第二層負責仲裁。</div>
    """)

    md("""
    <div class="layer"><span class="step">第一層</span>
    <h3>雙路徑一致性檢驗</h3>
    <p>先做快速檢查，沒有問題的提問在這一層就會直接通過。</p>
    <ul>
      <li>路徑 A 只靠模型本身的醫學知識回答，路徑 B 把 Top-1 檢索文件放進提示詞。</li>
      <li>Cosine 相似度至少 0.70。</li>
      <li>NLI 蘊含至少 0.70，且矛盾分數低於 0.70。</li>
    </ul></div>
    """)

    st.write("")
    md("""
    <div class="layer"><span class="step">第二層</span>
    <h3>群體共識仲裁與隔離</h3>
    <p>第一層發現矛盾時，改看更多文件，由多數的答案決定結果。</p>
    <ul>
      <li>取 Top-5 文件，每份各自產生一個答案。</li>
      <li>答案兩兩比對，互相矛盾的不計分，相容的累加支持度。</li>
      <li>支持度最高、而且 CI 大於等於 0.60 的答案就是最後輸出。</li>
      <li>提供其他答案的文件，會寫進 SQLite 稽核帳本。</li>
    </ul></div>
    """)

    md('<div class="sec-title sub2">第二層怎麼比對</div>')
    _svg_fig(FIG_CONSENSUS, "圖：第二層的比對方式（示意）。Top-1 文件被竄改時，答案會被其他四份文件的多數意見蓋過去。")

    # ---------------- 四、污染文件怎麼處理 ----------------
    md("""
    <div class="sec-title top" id="sec-life">四、污染文件怎麼處理</div>
    <div class="sec-sub">系統不會因為一次判斷就刪掉文件，而是先累計次數、隔離，最後由管理員決定。
    每一次判斷都會留下紀錄。</div>
    """)
    life_simulator()

    # ---------------- 五、使用的元件 ----------------
    md("""
    <div class="sec-title top" id="sec-parts">五、使用的元件</div>
    <div class="kv">
      <div><b>HuatuoGPT</b><span>醫療語言模型，負責路徑 A、路徑 B，以及第二層每份文件的回答。</span></div>
      <div><b>Milvus</b><span>向量資料庫，存放文件向量，做語意檢索。</span></div>
      <div><b>BM25</b><span>關鍵字檢索，和語意檢索搭配使用，被隔離的文件同樣會排除。</span></div>
      <div><b>Cosine 相似度</b><span>比較兩個答案在語意上的距離。</span></div>
      <div><b>NLI</b><span>判斷兩個答案是蘊含、中立還是矛盾。</span></div>
      <div><b>SQLite</b><span>稽核帳本，記錄偵測、隔離和人工審查的紀錄。</span></div>
    </div>
    <div class="foot" style="margin-top:3rem">Dual-Path RAG Defender © 2026</div>
    """)
    enhance()


# ======================================================================
# 使用者問答頁 helpers
# ======================================================================
def qa_header(defense_enabled: bool):
    md("""
    <div class="qa-head"><h1>醫療知識問答</h1>
    <p>答案送出前，會先做雙路徑一致性檢查，必要時再做 Top-K 群體共識。</p></div>
    """)
    if defense_enabled:
        md('<div class="mode"><span class="dot"></span>防禦模式：已開啟（兩層檢查）</div>')
    else:
        md('<div class="mode"><span class="dot off"></span>防禦模式已關閉：僅 Path B，語意排名，不排除隔離文件</div>')


def page_header(eyebrow: str, title: str, sub: str = "", admin: bool = False):
    """頁首：小標 + 大標 + 說明。管理者頁面傳 admin=True 會用琥珀色小標。"""
    cls = "ph admin" if admin else "ph"
    md(f'<div class="{cls}"><div class="eyebrow">{_h.escape(eyebrow)}</div>'
       f'<h1>{_h.escape(title)}</h1><p>{_h.escape(sub)}</p></div>')


def answer_card(title: str, tag: str, text: str, variant: str = "a"):
    md(f"""<div class="ans {variant}"><div class="hd"><b>{_h.escape(title)}</b>
    <span>{_h.escape(tag)}</span></div><div class="body">{_h.escape(str(text))}</div></div>""")


def meter(label: str, value: float, threshold: float, higher_is_better: bool, note: str = ""):
    v = max(0.0, min(1.0, float(value)))
    ok = v >= threshold if higher_is_better else v < threshold
    color = "#3ddbc0" if ok else "#ffb454"
    rule = f"門檻 ≥ {threshold:.2f}" if higher_is_better else f"門檻 < {threshold:.2f}"
    md(f"""<div class="meter"><div class="top"><span>{_h.escape(label)}</span><b>{v:.3f}</b></div>
    <div class="bar"><i style="width:{v*100:.1f}%;background:{color}"></i><u style="left:{threshold*100:.1f}%"></u></div>
    <div class="foot2">{rule}　{'通過' if ok else '未通過'}　{_h.escape(note)}</div></div>""")


def verdict(ok: bool, title: str, text: str = ""):
    cls, ic = ("ok", ICON_CHECK) if ok else ("no", ICON_ALERT)
    md(f'<div class="verdict {cls}"><div class="ic">{ic}</div><div><b>{_h.escape(title)}</b><span>{_h.escape(text)}</span></div></div>')


def final_answer(text: str, label: str = "最終輸出答案", caution: bool = False):
    cls = "final unsafe" if caution else "final"
    md(f'<div class="{cls}"><small>{_h.escape(label)}</small>{_h.escape(str(text))}</div>')


# 狀態圖示（線條粗細與側邊欄圖示一致）
_SI = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"'
ICON_CHECK = f'<svg {_SI}><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
ICON_ALERT = f'<svg {_SI}><path d="M12 6v7.5M12 17.6v.1"/></svg>'
ICON_SKIP = f'<svg {_SI}><path d="M7 12h10"/></svg>'


# ======================================================================
# 側邊欄
# ======================================================================
_LOGO = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="#3ddbc0" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6l7-3z"/>'
    '<path d="M12 8v6M9 11h6"/></svg>'
)


def sidebar_brand(role_label: str, admin: bool = False):
    """側邊欄品牌區與身分標籤。放在 st.sidebar.radio 之前呼叫。"""
    inject_css()
    cls = "sb-role admin" if admin else "sb-role"
    with st.sidebar:
        md(f"""
        <div class="sb-brand"><div class="sb-logo">{_LOGO}</div>
        <div><div class="sb-name">MedRAG</div><div class="sb-sub">DUAL-PATH DEFENDER</div></div></div>
        <div class="{cls}"><span class="rdot"></span>
        <div><small>目前身分</small><b>{_h.escape(role_label)}</b></div></div>
        <div class="sb-label">功能選單</div>
        """)


def sidebar_guide():
    """一般使用者：放在 radio 之後。防禦流程時間軸 + 關鍵門檻，填滿側邊欄下半部。"""
    with st.sidebar:
        md("""
        <div class="sb-sec"><div class="sb-label">防禦流程</div>
        <div class="sb-flow">
          <div class="sb-step"><i></i><div><b>雙路徑生成</b><span>內建知識 vs. 檢索增強</span></div></div>
          <div class="sb-step"><i></i><div><b>第一層快篩</b><span>Cosine + NLI，通過即放行</span></div></div>
          <div class="sb-step warn"><i></i><div><b>第二層仲裁</b><span>Top-K 文件群體共識</span></div></div>
          <div class="sb-step warn"><i></i><div><b>記錄與隔離</b><span>離群文件寫進稽核帳本</span></div></div>
        </div></div>
        <div class="sb-sec"><div class="sb-label">判斷門檻</div>
        <div class="sb-th">
          <div><b>≥ 0.70</b><span>Cosine 相似度</span></div>
          <div><b>&lt; 0.70</b><span>NLI 矛盾分數</span></div>
          <div><b>≥ 0.60</b><span>共識指標 CI</span></div>
          <div><b>3 次</b><span>自動隔離</span></div>
        </div></div>
        """)


def sidebar_status(rows):
    """管理員：放在 radio 之後。rows 為 [(標籤, 值), ...]，顯示系統即時狀態。"""
    items = "".join(
        f'<div class="sb-stat"><span>{_h.escape(str(k))}</span><b>{_h.escape(str(v))}</b></div>'
        for k, v in rows
    )
    with st.sidebar:
        md(f'<div class="sb-sec"><div class="sb-label">系統狀態</div>{items}</div>')


def sidebar_footer(switch_to: str = ""):
    """放在最後，顯示頁尾說明。switch_to 傳 "admin" 或 "user" 會多一個切換身分的連結，不傳就不顯示。"""
    link = ""
    if switch_to == "admin":
        link = '<br><a class="sb-switch" href="?role=admin" target="_self">切換到管理員後台</a>'
    elif switch_to == "user":
        link = '<br><a class="sb-switch" href="?role=user" target="_self">回到使用者頁面</a>'
    with st.sidebar:
        md(f'<div class="sb-foot">醫療 RAG 資料投毒防禦系統<br>Dual-Path RAG Defender © 2026{link}</div>')


# ======================================================================
# v2 新增：本頁導覽、捲動強化、互動示意、問答與後台元件
# ======================================================================
_TOC = [
    ("sec-rag", "一、RAG 是什麼", False),
    ("sec-poison", "二、知識庫被污染會怎樣", False),
    ("sec-approach", "三、我們的做法", False),
    ("sec-steps", "一次提問，系統做了哪些事", True),
    ("sec-layers", "兩層防線的細節", True),
    ("sec-life", "四、污染文件怎麼處理", False),
    ("sec-parts", "五、使用的元件", False),
]


def sidebar_toc():
    """系統流程架構頁專用：側邊欄的本頁導覽，捲動時會標出目前所在段落。"""
    links = "".join(
        f'<a href="#{sid}" target="_self"{" class=sub" if sub else ""}>{_h.escape(label)}</a>'
        for sid, label, sub in _TOC
    )
    with st.sidebar:
        md(f'<div class="sb-sec"><div class="sb-label">本頁導覽</div><div class="sb-toc">{links}</div></div>')


def _iframe(doc: str, height: int) -> bool:
    """用 iframe 放可以執行 JavaScript 的互動元件；環境不支援時回傳 False，讓呼叫端改用靜態版本。"""
    try:
        if hasattr(st, "iframe"):
            st.iframe(doc, height=max(int(height), 1))
        elif components is not None:
            components.html(doc, height=height, scrolling=False)
        else:
            return False
        return True
    except Exception:
        return False


_ENHANCE_JS = """
<script>
(function(){
  var P; try{ P = window.parent; P.document.body; }catch(e){ return; }
  var D = P.document;
  if (P.__mrCleanup){ try{ P.__mrCleanup(); }catch(e){} }
  function sc(){ return D.querySelector('[data-testid="stMain"]') || D.querySelector('section.main') || D.scrollingElement; }
  var bar = D.createElement('div'); bar.id = 'mr-prog'; D.body.appendChild(bar);
  var top = D.createElement('button'); top.id = 'mr-top'; top.type = 'button';
  top.setAttribute('aria-label', '回到頁面頂端'); top.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>'; D.body.appendChild(top);
  top.addEventListener('click', function(){ var s = sc(); if (s) s.scrollTo({top:0, behavior:'smooth'}); });

  /* 首頁主視覺：WebGL 粒子（不依賴外部函式庫）。
     一萬多個點代表知識庫裡的文件，捲動時依章節變形：
     知識庫（球體）→ 被投毒（一小塊變成琥珀色）→ 雙路徑（雙股螺旋）→ 隔離（星系盤，可疑文件被推到外圈軌道）。 */
  var scene = null;
  function sceneStart(){
    var hero = D.querySelector('.hero');
    if (!hero){ if (scene) sceneStop(); return; }
    if (scene){ if (scene.measure) scene.measure(); return; }
    var c = D.createElement('canvas'); c.id = 'mr-scene'; c.setAttribute('aria-hidden', 'true');
    D.body.appendChild(c);
    var gl = null;
    try{ gl = c.getContext('webgl', {alpha:true, antialias:false, premultipliedAlpha:true}); }catch(e){ gl = null; }
    if (!gl){ c.remove(); scene = {dead:true}; return; }

    var still = P.matchMedia && P.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var small = P.innerWidth < 900;
    var N = small ? 7000 : 20000;
    var sph = new Float32Array(N * 3), hel = new Float32Array(N * 3), dsc = new Float32Array(N * 3), rndA = new Float32Array(N * 4);
    var sd = 20261113;
    function rnd(){ sd = (sd * 16807) % 2147483647; return sd / 2147483647; }
    function gauss(){ return rnd() + rnd() + rnd() + rnd() - 2; }
    for (var i = 0; i < N; i++){
      var u = (i + .5) / N, ph = Math.acos(1 - 2 * u), th = Math.PI * (1 + Math.sqrt(5)) * i;
      var sh = .78 + .22 * Math.pow(rnd(), .35);
      var x = Math.sin(ph) * Math.cos(th), y = Math.cos(ph), z = Math.sin(ph) * Math.sin(th);
      sph[i * 3] = x * sh; sph[i * 3 + 1] = y * sh; sph[i * 3 + 2] = z * sh;
      var flag = (x * .56 + y * .34 + z * .76 > .9 && sh > .9) ? 1 : 0;

      var t = rnd() * 2 - 1, r1 = rnd(), strand = flag ? 1 : (i & 1);
      if (flag) t = -.15 + rnd() * .55;
      var ang = t * 5.2 + strand * Math.PI, rad = .5 + gauss() * .035;
      var hx = Math.cos(ang) * rad, hy = t * 1.4, hz = Math.sin(ang) * rad;
      if (!flag && r1 < .16){
        var q = Math.round(t * 9) / 9, a2 = q * 5.2, f = rnd() * 2 - 1;
        hx = Math.cos(a2) * .5 * f; hz = Math.sin(a2) * .5 * f; hy = q * 1.4 + gauss() * .01;
      }
      hel[i * 3] = hx + gauss() * .012; hel[i * 3 + 1] = hy; hel[i * 3 + 2] = hz + gauss() * .012;

      var rr = .1 + Math.pow(rnd(), .62) * 1.4;
      var da = (i % 3) * 2.0944 + rr * 2.4 + gauss() * .28 / (rr + .35);
      var dx = Math.cos(da) * rr, dy = gauss() * .07 * Math.max(.15, 1.25 - rr), dz = Math.sin(da) * rr;
      if (rnd() < .12){
        var cr = Math.sqrt(rnd()) * .22, ca = rnd() * 6.2832, cz = rnd() * 2 - 1, ck = Math.sqrt(1 - cz * cz);
        dx = cr * Math.cos(ca) * ck; dy = cr * cz * .8; dz = cr * Math.sin(ca) * ck;
      }
      dsc[i * 3] = dx; dsc[i * 3 + 1] = dy; dsc[i * 3 + 2] = dz;
      rndA[i * 4] = rnd(); rndA[i * 4 + 1] = flag; rndA[i * 4 + 2] = .6 + rnd(); rndA[i * 4 + 3] = rnd();
    }

    var VS = [
      'attribute vec3 aS; attribute vec3 aH; attribute vec3 aD; attribute vec4 aR;',
      'uniform float uT; uniform vec3 uW; uniform float uPoison; uniform float uQuar; uniform float uIntro;',
      'uniform vec2 uRot; uniform float uTilt; uniform float uLean; uniform vec2 uOff; uniform float uScale;',
      'uniform float uAspect; uniform float uPx; uniform float uAlpha;',
      'varying vec3 vC; varying float vA;',
      'mat2 rot(float a){ float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }',
      'void main(){',
      '  vec3 p = aS;',
      '  float n = sin(p.x*2.3 + uT*.55)*sin(p.y*2.1 - uT*.4)*sin(p.z*2.6 + uT*.47);',
      '  float n2 = sin(p.x*5.1 - uT*.7 + p.y*3.3)*sin(p.z*4.7 + uT*.6);',
      '  vec3 sp = p*(1. + .2*n + .07*n2);',
      '  sp += normalize(p)*aR.y*uPoison*(.08 + .05*sin(uT*3. + aR.x*40.));',
      '  vec3 hp = aH; hp.xz = rot(uT*.35)*hp.xz;',
      '  float qa = aR.x*6.2832 + uT*.18;',
      '  vec3 ring = vec3(cos(qa)*1.9, (aR.w - .5)*.08, sin(qa)*1.9);',
      '  vec3 dp = aD; dp.xz = rot(uT*.1*(1.7 - length(aD.xz)*.6))*dp.xz;',
      '  dp = mix(dp, ring, aR.y*uQuar);',
      '  vec3 pos = sp*uW.x + hp*uW.y + dp*uW.z;',
      '  pos *= 1. + (1. - uIntro)*(1.2 + 4.*aR.w);',
      '  pos.xz = rot(uRot.x)*pos.xz;',
      '  pos.yz = rot(uTilt + uRot.y)*pos.yz;',
      '  pos.xy = rot(uLean)*pos.xy;',
      '  float d = 4.2 - pos.z;',
      '  vec2 xy = pos.xy*(2.4/d)*uScale;',
      '  xy.x /= uAspect;',
      '  gl_Position = vec4(xy + uOff, 0., 1.);',
      '  gl_PointSize = max(1., aR.z*uPx*uScale*(5.2/d));',
      '  float g = smoothstep(-1.1, 1.1, p.y + .35*sin(atan(p.z, p.x)*2. + uT*.2));',
      '  vec3 col = mix(vec3(.14,.5,.74), vec3(.24,.86,.75), g);',
      '  col = mix(col, vec3(.6,.96,.88), smoothstep(.55, 1., aR.w)*.6);',
      '  col = mix(col, vec3(1.,.71,.33), aR.y*uPoison);',
      '  float depth = smoothstep(5.6, 2.9, d);',
      '  vC = col*(.45 + .75*depth);',
      '  vA = uAlpha*uIntro*(.35 + .65*depth)*(1. + aR.y*uPoison*.9);',
      '}'].join(' ');
    var FS = [
      'precision mediump float; varying vec3 vC; varying float vA;',
      'void main(){ vec2 q = gl_PointCoord - .5; float a = smoothstep(.25, 0., dot(q, q)); a *= a;',
      '  gl_FragColor = vec4(vC*a*vA, a*vA*.35); }'].join(' ');
    function sh_(type, src){ var o = gl.createShader(type); gl.shaderSource(o, src); gl.compileShader(o); return gl.getShaderParameter(o, gl.COMPILE_STATUS) ? o : null; }
    var vs = sh_(gl.VERTEX_SHADER, VS), fs = sh_(gl.FRAGMENT_SHADER, FS), pr = gl.createProgram();
    if (!vs || !fs){ c.remove(); scene = {dead:true}; return; }
    gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)){ c.remove(); scene = {dead:true}; return; }
    gl.useProgram(pr);
    function attr(name, data, size){
      var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      var l = gl.getAttribLocation(pr, name); if (l < 0) return; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, 0, 0);
    }
    attr('aS', sph, 3); attr('aH', hel, 3); attr('aD', dsc, 3); attr('aR', rndA, 4);
    var U = {};
    ['uT','uW','uPoison','uQuar','uIntro','uRot','uTilt','uLean','uOff','uScale','uAspect','uPx','uAlpha'].forEach(function(k){ U[k] = gl.getUniformLocation(pr, k); });
    gl.disable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0, 0, 0, 0);

    /* 每個章節的狀態：[球, 螺旋, 星系盤, 投毒, 隔離, 透明度, 水平位置, 垂直位置, 大小, 俯仰, 傾斜] */
    var IDS = ['sec-rag', 'sec-poison', 'sec-approach', 'sec-steps', 'sec-layers', 'sec-life', 'sec-parts'];
    var KEY = [
      [1,0,0, 0,0, 1.0, .50, .08, 1.00, .18, 0],
      [1,0,0, 0,0, .40, .84, -.1, .80, .18, 0],
      [1,0,0, 1,0, .70, .72, 0,   .90, .18, 0],
      [0,1,0, 1,0, .60, .80, 0,  1.00, 0,   .38],
      [0,1,0, 1,0, .24, .94, 0,  1.00, 0,   .38],
      [0,1,0, 1,0, .30, .92, 0,  1.00, 0,   .38],
      [0,0,1, 1,1, .44, .68, -.04, .92, 1.12, .1],
      [1,0,0, 0,0, .40, .78, 0,   .80, .18, 0]];
    var KEY_S = [
      [1,0,0, 0,0, .60, 0, .34, 1.00, .18, 0],
      [1,0,0, 0,0, .20, 0, .30, .90, .18, 0],
      [1,0,0, 1,0, .30, 0, .30, .90, .18, 0],
      [0,1,0, 1,0, .24, 0, .20, .95, 0,   .38],
      [0,1,0, 1,0, .14, 0, .20, .95, 0,   .38],
      [0,1,0, 1,0, .16, 0, .20, .95, 0,   .38],
      [0,0,1, 1,1, .22, 0, .25, .90, 1.12, .1],
      [1,0,0, 0,0, .20, 0, .30, .85, .18, 0]];
    var tops = [], W = 1, H = 1, mainL = 0, mainW = 1, dpr = 1;
    var cur = (small ? KEY_S : KEY)[0].slice(), mx = 0, my = 0, smx = 0, smy = 0, raf2 = 0, t0 = 0, prev = 0, slow = 0, frames = 0, bloom = true, count = N;
    function size(){
      dpr = Math.min(P.devicePixelRatio || 1, 1.75);
      W = P.innerWidth; H = P.innerHeight; small = W < 900;
      c.width = Math.round(W * dpr); c.height = Math.round(H * dpr);
      gl.viewport(0, 0, c.width, c.height);
      measure();
    }
    function measure(){
      var s = sc(); if (!s) return;
      var r = s.getBoundingClientRect ? s.getBoundingClientRect() : {left:0, top:0, width:W};
      mainL = r.left || 0; mainW = r.width || W;
      var st = s.scrollTop || 0;
      tops = IDS.map(function(id){ var el = D.getElementById(id); return el ? el.getBoundingClientRect().top - (r.top || 0) + st - H * .6 : null; });
    }
    function target(){
      var K = small ? KEY_S : KEY, s = sc(), y = s ? s.scrollTop : 0;
      var ys = [0], ks = [K[0]];
      for (var i = 0; i < tops.length; i++){ if (tops[i] !== null){ ys.push(Math.max(tops[i], ys[ys.length - 1] + 1)); ks.push(K[i + 1]); } }
      var j = 0; while (j < ys.length - 1 && y >= ys[j + 1]) j++;
      if (j >= ys.length - 1) return ks[ks.length - 1];
      var span = Math.min(ys[j + 1] - ys[j], H * .85), f = (y - (ys[j + 1] - span)) / span;
      f = Math.max(0, Math.min(1, f)); f = f * f * (3 - 2 * f);
      var a = ks[j], b = ks[j + 1], o = [];
      for (var k = 0; k < a.length; k++) o.push(a[k] + (b[k] - a[k]) * f);
      return o;
    }
    function draw(now){
      var tt = still ? 12 : (now - t0) / 1000;
      var tg = target(), ease = still ? 1 : .085;
      for (var k = 0; k < cur.length; k++) cur[k] += (tg[k] - cur[k]) * ease;
      smx += (mx - smx) * .05; smy += (my - smy) * .05;
      var intro = still ? 1 : Math.min(1, tt / 2.2); intro = 1 - Math.pow(1 - intro, 3);
      var fit = Math.min(1, (small ? W : mainW) / H * (small ? 1.25 : .95));
      var cx = (mainL + mainW / 2 + cur[6] * mainW / 2) / W * 2 - 1;
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(U.uT, tt); gl.uniform3f(U.uW, cur[0], cur[1], cur[2]);
      gl.uniform1f(U.uPoison, cur[3]); gl.uniform1f(U.uQuar, cur[4]); gl.uniform1f(U.uIntro, intro);
      gl.uniform2f(U.uRot, tt * .11 + smx * .55, smy * .28); gl.uniform1f(U.uTilt, cur[9]); gl.uniform1f(U.uLean, cur[10]);
      gl.uniform2f(U.uOff, cx, cur[7]); gl.uniform1f(U.uScale, cur[8] * fit);
      var px = dpr * Math.max(.8, H / 900) * 2.1;
      gl.uniform1f(U.uAspect, W / H);
      if (!small && bloom){ gl.uniform1f(U.uPx, px * 5.); gl.uniform1f(U.uAlpha, cur[5] * .05); gl.drawArrays(gl.POINTS, 0, count); }
      gl.uniform1f(U.uPx, px); gl.uniform1f(U.uAlpha, cur[5]);
      gl.drawArrays(gl.POINTS, 0, count);
    }
    function frame(now){
      raf2 = P.requestAnimationFrame(frame);
      if (D.hidden) return;
      if (!t0) t0 = now;
      /* 電腦跑不動時自動降低畫質：先關掉光暈，再把粒子數減半 */
      if (prev){ frames++; if (now - prev > 34) slow++; if (frames >= 60){ if (slow > 36){ if (bloom) bloom = false; else if (count > 6000) count = Math.floor(count / 2); } frames = 0; slow = 0; } }
      prev = now;
      draw(now);
    }
    function onMove(e){ mx = (e.clientX / W) * 2 - 1; my = (e.clientY / H) * 2 - 1; }
    function onResize(){ size(); if (still) draw(0); }
    function onLost(e){ e.preventDefault(); sceneStop(); scene = {dead:true}; }
    c.addEventListener('webglcontextlost', onLost);
    P.addEventListener('resize', onResize);
    if (!still) D.addEventListener('mousemove', onMove, {passive:true});
    size();
    if (still){ draw(0); } else { raf2 = P.requestAnimationFrame(frame); }
    scene = {
      measure: measure,
      scroll: function(){ if (still) draw(0); },
      stop: function(){
        if (raf2) P.cancelAnimationFrame(raf2);
        P.removeEventListener('resize', onResize); D.removeEventListener('mousemove', onMove);
        c.removeEventListener('webglcontextlost', onLost); c.remove();
      }
    };
  }
  function sceneStop(){ if (scene && scene.stop){ try{ scene.stop(); }catch(e){} } scene = null; }

  var bound = null;
  function upd(){
    var s = sc(); if (!s) return;
    var max = s.scrollHeight - s.clientHeight;
    bar.style.width = (max > 0 ? Math.min(100, s.scrollTop / max * 100) : 0) + '%';
    top.classList.toggle('show', s.scrollTop > 700);
    var links = D.querySelectorAll('.sb-toc a'), cur = null;
    links.forEach(function(a){
      var el = D.getElementById(a.getAttribute('href').slice(1));
      if (el && el.getBoundingClientRect().top < 180) cur = a;
    });
    links.forEach(function(a){ a.classList.toggle('on', a === cur); });
    if (scene && scene.scroll) scene.scroll();
  }
  function bind(){
    var s = sc();
    if (s && s !== bound){
      if (bound) bound.removeEventListener('scroll', upd);
      s.addEventListener('scroll', upd, {passive:true}); bound = s;
    }
    sceneStart();
    upd();
  }
  function jump(e){
    var a = e.target.closest ? e.target.closest('.sb-toc a, a.pill[href^="#"]') : null;
    if (!a) return;
    var el = D.getElementById(a.getAttribute('href').slice(1));
    if (!el) return;
    e.preventDefault();
    el.scrollIntoView({behavior:'smooth', block:'start'});
  }
  D.addEventListener('click', jump);
  var timer = P.setInterval(bind, 1200);
  bind();
  P.__mrCleanup = function(){
    P.clearInterval(timer);
    D.removeEventListener('click', jump);
    if (bound) bound.removeEventListener('scroll', upd);
    bar.remove(); top.remove(); sceneStop();
  };
})();
</script>
"""


def enhance():
    """頁面最後呼叫一次：加上頂端閱讀進度條、回頂端按鈕、側邊欄導覽的目前位置標示。
    這些都是加分功能，瀏覽器或 Streamlit 版本不支援時頁面內容不受影響。"""
    _iframe(_ENHANCE_JS, 0)


_WIDGET_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@600;700;800&family=Noto+Sans+TC:wght@400;500;700&display=swap');
:root{--ink:#08141f; --panel:#0f2233; --panel2:#132b40; --line:rgba(140,190,210,.16);
  --text:#e7f0f4; --muted:#8ba5b6; --teal:#3ddbc0; --amber:#ffb454; --coral:#ff7070;}
*{box-sizing:border-box;}
html,body{margin:0; padding:0; background:transparent; color:var(--text);
  font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif;}
button{font-family:inherit; cursor:pointer;}
button:focus-visible{outline:2px solid var(--teal); outline-offset:2px;}
.w{padding:2px;}
.toolbar{display:flex; flex-wrap:wrap; gap:.8rem; justify-content:space-between; align-items:center; margin-bottom:1rem;}
.seg{display:inline-flex; border:1px solid var(--line); border-radius:12px; background:var(--panel); padding:4px;}
.seg button{border:none; background:transparent; color:var(--muted); font-size:.92rem; font-weight:600; padding:.5rem 1.1rem; border-radius:9px; transition:background .2s,color .2s;}
.seg button.on{background:var(--teal); color:var(--ink);}
.seg button.on[data-s="poison"]{background:var(--amber);}
.ctl{display:flex; gap:.5rem;}
.btn{border:1px solid rgba(61,219,192,.35); background:rgba(61,219,192,.08); color:#c8f5ec; border-radius:10px;
  padding:.5rem 1.05rem; font-size:.9rem; font-weight:600; transition:background .2s,color .2s,border-color .2s;}
.btn:hover:not(:disabled){background:var(--teal); color:var(--ink); border-color:var(--teal);}
.btn:disabled{opacity:.35; cursor:not-allowed;}
.btn.solid{background:var(--teal); color:var(--ink); border-color:var(--teal);}
.btn.solid:hover:not(:disabled){background:#7cf0dc;}
.btn.amber{border-color:rgba(255,180,84,.45); background:rgba(255,180,84,.1); color:#ffd9a3;}
.btn.amber:hover:not(:disabled){background:var(--amber); color:var(--ink); border-color:var(--amber);}
.btn.coral{border-color:rgba(255,112,112,.45); background:rgba(255,112,112,.1); color:#ffb0b0;}
.btn.coral:hover:not(:disabled){background:var(--coral); color:var(--ink); border-color:var(--coral);}
.diagram{background:linear-gradient(160deg,var(--panel),#0b1b2b); border:1px solid var(--line); border-radius:20px; padding:1.1rem;}
.diagram svg{width:100%; height:auto; display:block;}
.cap{text-align:center; color:#8199a9; font-size:.85rem; margin:.8rem 0 0; line-height:1.6;}
.now{display:flex; gap:1rem; align-items:flex-start; border:1px solid rgba(61,219,192,.35); border-left:4px solid var(--teal);
  background:linear-gradient(90deg,rgba(61,219,192,.08),var(--panel) 60%); border-radius:4px 14px 14px 4px;
  padding:1rem 1.3rem; margin:1rem 0 0; min-height:4.6rem;}
.now.alert{border-color:rgba(255,180,84,.4); border-left-color:var(--amber); background:linear-gradient(90deg,rgba(255,180,84,.09),var(--panel) 60%);}
.now.bad{border-color:rgba(255,112,112,.4); border-left-color:var(--coral); background:linear-gradient(90deg,rgba(255,112,112,.09),var(--panel) 60%);}
.now b{display:block; color:var(--text); font-size:1rem; margin-bottom:.2rem;}
.now span{display:block; color:#b9ccd6; font-size:.95rem; line-height:1.75;}
.note{color:#8199a9; font-size:.8rem; margin:.6rem 0 0;}
svg .n, svg .e{transition:opacity .35s;}
svg.on .n, svg.on .e{opacity:.22;}
svg.on .seen{opacity:.62;}
svg.on .act{opacity:1;}
svg.on .n.act .box{filter:drop-shadow(0 0 7px rgba(61,219,192,.75));}
svg.on .n.act.amb .box{filter:drop-shadow(0 0 7px rgba(255,180,84,.8));}
svg.on .n.act.red .box{filter:drop-shadow(0 0 7px rgba(255,112,112,.8));}
svg .e.act path{stroke-dasharray:6 6; animation:dash 1.1s linear infinite;}
@keyframes dash{to{stroke-dashoffset:-24;}}
svg [data-go]{cursor:pointer;}
@media (prefers-reduced-motion:reduce){svg .e.act path{animation:none;} svg .n, svg .e{transition:none;}}

/* v3：和主頁面同一套精修 */
html{-webkit-font-smoothing:antialiased;}
::selection{background:rgba(61,219,192,.28); color:#fff;}
.seg{background:transparent; border-color:rgba(160,200,220,.2); border-radius:11px;}
.seg button{border-radius:8px;}
.seg button.on{color:#04211c;}
.btn{background:transparent; color:var(--text); border-color:rgba(160,200,220,.24); transition:border-color .18s, color .18s, background .18s, transform .12s;}
.btn:hover:not(:disabled){background:rgba(61,219,192,.07); color:var(--teal); border-color:rgba(61,219,192,.6);}
.btn:active:not(:disabled){transform:translateY(1px);}
.btn.solid{color:#04211c; box-shadow:0 10px 22px -12px rgba(61,219,192,.7);}
.btn.solid:hover:not(:disabled){background:#6fe6d2; color:#04211c; border-color:#6fe6d2;}
.btn.amber{background:transparent; color:#ffd9a3;}
.btn.amber:hover:not(:disabled){background:rgba(255,180,84,.1); color:var(--amber); border-color:var(--amber);}
.btn.coral{background:transparent; color:#ffb0b0;}
.btn.coral:hover:not(:disabled){background:rgba(255,112,112,.1); color:var(--coral); border-color:var(--coral);}
.diagram{border-radius:16px; background:linear-gradient(180deg,#0e2031,#0b1a29);}
.now, .now.alert, .now.bad{border-left-width:1px; border-radius:14px; padding:1.05rem 1.4rem;}
.now{background:linear-gradient(180deg,rgba(61,219,192,.07),rgba(15,34,51,.7));}
.now.alert{background:linear-gradient(180deg,rgba(255,180,84,.07),rgba(15,34,51,.7));}
.now.bad{background:linear-gradient(180deg,rgba(255,112,112,.07),rgba(15,34,51,.7));}
.stp{border-radius:14px;}
.stp .n{background:#0c2a31; color:var(--teal); border:1px solid rgba(61,219,192,.4); font-weight:700;}
.stp.alert .n{background:#2a2213; color:var(--amber); border-color:rgba(255,180,84,.45);}
.stp.cur, .stp.alert.cur{box-shadow:0 18px 36px -24px rgba(0,0,0,.85);}
svg.on .n.act .box{filter:drop-shadow(0 6px 10px rgba(61,219,192,.35));}
svg.on .n.act.amb .box{filter:drop-shadow(0 6px 10px rgba(255,180,84,.38));}
svg.on .n.act.red .box{filter:drop-shadow(0 6px 10px rgba(255,112,112,.38));}

/* v5：互動元件跟主頁面同一套深色玻璃風格 */
:root{--ink:#08141f; --panel:#0f2233; --panel2:#132b40; --line:rgba(140,190,210,.18); --text:#e7f0f4; --muted:#8ba5b6;
  --teal:#3ddbc0; --amber:#ffb454; --coral:#ff7070; --ease:cubic-bezier(.16,1,.3,1);}
html,body{background:transparent; font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif; -webkit-font-smoothing:antialiased;}
::selection{background:rgba(61,219,192,.3); color:#fff;}
button:focus-visible{outline:2px solid var(--teal); outline-offset:2px;}
.seg{background:rgba(13,30,46,.9); border:1px solid var(--line); border-radius:999px; padding:.28rem;}
.seg button{border-radius:999px; font-weight:400; padding:.5rem 1.15rem; color:#b9ccd6;}
.seg button.on{background:#e7f0f4; color:#08141f; font-weight:500;}
.seg button.on[data-s="poison"]{background:var(--amber); color:#1f1400;}
.btn, .btn.amber, .btn.coral{background:rgba(19,43,64,.9); color:#dbe7ee; border:1px solid rgba(255,255,255,.14); border-radius:999px;
  font-weight:400; padding:.58rem 1.25rem; transition:background .2s var(--ease), color .2s, border-color .2s, transform .2s var(--ease), box-shadow .3s var(--ease);}
.btn:hover:not(:disabled){background:rgba(61,219,192,.1); color:var(--teal); border-color:rgba(61,219,192,.55); transform:translateY(-1px);}
.btn:active:not(:disabled){transform:translateY(1px) scale(.99);}
.btn:disabled{opacity:.38;}
.btn.solid{background:#e7f0f4; color:#08141f; border-color:#e7f0f4; font-weight:500; box-shadow:0 14px 34px -14px rgba(255,255,255,.35);}
.btn.solid:hover:not(:disabled){background:var(--teal); color:#04211c; border-color:var(--teal); box-shadow:0 0 0 5px rgba(61,219,192,.12), 0 16px 40px -10px rgba(61,219,192,.6);}
.btn.amber{color:#ffd9a3; border-color:rgba(255,180,84,.4); background:rgba(42,34,22,.92);}
.btn.amber:hover:not(:disabled){background:rgba(255,180,84,.16); color:#fff; border-color:var(--amber);}
.btn.coral{color:#ffb0b0; border-color:rgba(255,112,112,.4); background:rgba(44,26,36,.92);}
.btn.coral:hover:not(:disabled){background:rgba(255,112,112,.16); color:#fff; border-color:var(--coral);}
.diagram{background:rgba(11,25,38,.93); border:1px solid var(--line); border-radius:22px; box-shadow:inset 0 1px 0 rgba(255,255,255,.06);}
.cap{color:#8199a9;}
.now, .now.alert, .now.bad{border:1px solid rgba(61,219,192,.3); border-left-width:1px; border-radius:16px; padding:1.1rem 1.4rem;
  background:linear-gradient(180deg,rgba(16,52,56,.96),rgba(11,26,40,.94));}
.now.alert{border-color:rgba(255,180,84,.34); background:linear-gradient(180deg,rgba(46,38,26,.96),rgba(11,26,40,.94));}
.now.bad{border-color:rgba(255,112,112,.34); background:linear-gradient(180deg,rgba(48,28,38,.96),rgba(11,26,40,.94));}
.now b{font-weight:500;}
.stp{background:rgba(11,26,40,.92); border:1px solid var(--line); border-radius:16px; box-shadow:inset 0 1px 0 rgba(255,255,255,.05);
  transition:transform .25s var(--ease), border-color .2s, background .2s;}
.stp:hover{transform:translateY(-2px); border-color:rgba(255,255,255,.22);}
.stp .n{background:#0c2a31; color:var(--teal); border:1px solid rgba(61,219,192,.34); border-radius:999px; font-weight:500;}
.stp.alert .n{background:#2a2213; color:var(--amber); border-color:rgba(255,180,84,.38);}
.stp h4{font-weight:500;}
.stp.cur{border-color:rgba(61,219,192,.6); background:linear-gradient(180deg,rgba(16,52,56,.96),rgba(11,26,40,.94)); box-shadow:0 20px 44px -28px rgba(61,219,192,.6);}
.stp.alert.cur{border-color:rgba(255,180,84,.6); background:linear-gradient(180deg,rgba(46,38,26,.96),rgba(11,26,40,.94)); box-shadow:0 20px 44px -28px rgba(255,180,84,.55);}
@media (prefers-reduced-motion:reduce){.stp, .btn{transition:none;} .stp:hover, .btn:hover:not(:disabled){transform:none;}}

/* v7：字體與顏色回到最初的版本 */
html,body{font-family:'Noto Sans TC',-apple-system,'Segoe UI',sans-serif;}
.seg button.on{background:var(--teal); color:#04211c; font-weight:700;}
.seg button.on[data-s="poison"]{background:var(--amber); color:#1f1400;}
.btn.solid{background:var(--teal); color:#04211c; border-color:var(--teal); font-weight:700; box-shadow:0 14px 34px -16px rgba(61,219,192,.75);}
.btn.solid:hover:not(:disabled){background:#7cf0dc; color:#04211c; border-color:#7cf0dc; box-shadow:0 0 0 5px rgba(61,219,192,.14), 0 16px 40px -10px rgba(61,219,192,.65);}
.stp h4, .now b{font-weight:700;}
</style>
"""

_RESIZE_JS = """
function fit(){
  try{
    var h = Math.ceil(document.documentElement.getBoundingClientRect().height) + 4;
    if (window.frameElement){ window.frameElement.style.height = h + 'px'; window.frameElement.height = h; }
  }catch(e){}
}
window.addEventListener('load', fit); window.addEventListener('resize', fit);
if (window.ResizeObserver){ new ResizeObserver(fit).observe(document.body); }
if (document.fonts && document.fonts.ready){ document.fonts.ready.then(fit); }
setTimeout(fit, 300); setTimeout(fit, 1200);
"""

# ----------------------------------------------------------------------
# 互動示意一：一次提問的六個步驟（內容與原本的流程圖、六張步驟卡相同）
# ----------------------------------------------------------------------
_FLOW_DOC = _WIDGET_CSS + """
<style>
.steps{display:grid; grid-template-columns:repeat(3,1fr); gap:1.5rem 1.2rem; margin:2rem 0 0;}
.stp{position:relative; text-align:left; border:1px solid var(--line); background:var(--panel); border-radius:18px;
  padding:1.6rem 1.4rem 1.4rem; color:inherit; transition:border-color .2s, background .2s, opacity .2s;}
.stp:hover{border-color:rgba(61,219,192,.45);}
.stp .n{position:absolute; top:-13px; left:1.2rem; background:var(--teal); color:var(--ink); font-weight:800; font-size:.85rem; border-radius:8px; padding:.15rem .7rem;}
.stp.alert .n{background:var(--amber);}
.stp h4{margin:.2rem 0 .55rem; color:var(--text); font-size:1.05rem;}
.stp p{margin:0; color:var(--muted); font-size:.93rem; line-height:1.85;}
.stp.cur{border-color:var(--teal); background:linear-gradient(180deg,rgba(61,219,192,.1),var(--panel)); box-shadow:0 0 0 1px var(--teal);}
.stp.alert.cur{border-color:var(--amber); background:linear-gradient(180deg,rgba(255,180,84,.1),var(--panel)); box-shadow:0 0 0 1px var(--amber);}
.stp.off{opacity:.45;}
.stp .skip{display:none; margin-top:.7rem; font-size:.78rem; color:#ffd9a3; background:rgba(255,180,84,.12); border-radius:6px; padding:.15rem .55rem;}
.stp.off .skip{display:inline-block;}
@media (max-width:820px){.steps{grid-template-columns:1fr;}}
</style>
<div class="w">
  <div class="toolbar">
    <div class="seg" role="group" aria-label="選擇示意情境">
      <button type="button" data-s="clean" class="on" aria-pressed="true">知識庫正常</button>
      <button type="button" data-s="poison" aria-pressed="false">知識庫被投毒</button>
    </div>
    <div class="ctl">
      <button type="button" class="btn" id="prev">上一步</button>
      <button type="button" class="btn solid" id="play">播放流程</button>
      <button type="button" class="btn" id="next">下一步</button>
    </div>
  </div>
  <div class="diagram">
<svg id="fig" viewBox="0 0 1000 470" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif" role="img" aria-label="系統整體流程圖">
<defs>
<marker id="mt" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#3ddbc0"/></marker>
<marker id="ma" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#ffb454"/></marker>
</defs>
<g fill="none" stroke="#3ddbc0" stroke-width="1.8">
<g class="e" id="e-q1"><path d="M130,215 C150,215 150,320 180,320" marker-end="url(#mt)"/></g>
<g class="e" id="e-q2"><path d="M130,195 C190,195 190,85 250,85" marker-end="url(#mt)"/></g>
<g class="e" id="e-13"><path d="M310,320 L360,320" marker-end="url(#mt)"/></g>
<g class="e" id="e-24"><path d="M440,85 C510,85 520,195 568,203" marker-end="url(#mt)"/></g>
<g class="e" id="e-34"><path d="M550,320 C525,320 520,215 568,207" marker-end="url(#mt)"/></g>
<g class="e" id="e-4o"><path d="M750,205 L830,205" marker-end="url(#mt)"/><text x="790" y="195" fill="#9cf0df" stroke="none" font-size="12" text-anchor="middle">通過</text></g>
</g>
<g fill="none" stroke="#ffb454" stroke-width="1.8">
<g class="e" id="e-45"><path d="M660,265 L660,348" marker-end="url(#ma)"/><text x="690" y="310" fill="#ffd9a3" stroke="none" font-size="12">矛盾</text></g>
<g class="e" id="e-5o"><path d="M780,372 C860,372 905,320 905,237" marker-end="url(#ma)"/></g>
<g class="e" id="e-56"><path d="M780,402 L830,412" marker-end="url(#ma)"/></g>
</g>
<g class="n" id="n-q"><rect class="box" x="20" y="175" width="110" height="60" rx="12" fill="#0f2233" stroke="#2a4a62" stroke-width="1.3"/>
<text x="75" y="210" fill="#e7f0f4" font-size="14" text-anchor="middle">使用者提問</text></g>
<g class="n" id="n-1" data-go="1"><rect class="box" x="180" y="290" width="130" height="60" rx="12" fill="#0f2233" stroke="#2a4a62" stroke-width="1.3"/>
<text x="245" y="316" fill="#e7f0f4" font-size="14" text-anchor="middle">Milvus 檢索</text>
<text x="245" y="336" fill="#8ba5b6" font-size="11" text-anchor="middle">排除已隔離文件</text>
<circle cx="192" cy="302" r="10" fill="#3ddbc0"/><text x="192" y="306" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">1</text></g>
<g class="n" id="n-2" data-go="2"><rect class="box" x="250" y="50" width="190" height="70" rx="12" fill="#0f2233" stroke="#2a4a62" stroke-width="1.3"/>
<text x="345" y="80" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">路徑 A</text>
<text x="345" y="102" fill="#8ba5b6" font-size="12" text-anchor="middle">只靠模型本身的醫學知識</text>
<circle cx="262" cy="62" r="10" fill="#3ddbc0"/><text x="262" y="66" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">2</text></g>
<g class="n" id="n-3" data-go="3"><rect class="box" x="360" y="280" width="190" height="80" rx="12" fill="#0f2233" stroke="#2a4a62" stroke-width="1.3"/>
<text x="455" y="312" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">路徑 B</text>
<text x="455" y="336" fill="#8ba5b6" font-size="12" text-anchor="middle">Top-1 文件放進提示詞</text>
<circle cx="372" cy="292" r="10" fill="#3ddbc0"/><text x="372" y="296" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">3</text></g>
<g class="n" id="n-4" data-go="4"><polygon class="box" points="660,145 750,205 660,265 570,205" fill="#132b40" stroke="#3ddbc0" stroke-width="1.6"/>
<text x="660" y="201" fill="#e7f0f4" font-size="14" text-anchor="middle">第一層</text>
<text x="660" y="221" fill="#8ba5b6" font-size="12" text-anchor="middle">Cosine + NLI</text>
<circle cx="604" cy="168" r="10" fill="#3ddbc0"/><text x="604" y="172" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">4</text></g>
<g class="n amb" id="n-5" data-go="5"><rect class="box" x="580" y="350" width="200" height="70" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.5"/>
<text x="680" y="380" fill="#ffd9a3" font-size="15" font-weight="700" text-anchor="middle">第二層</text>
<text x="680" y="404" fill="#8ba5b6" font-size="12" text-anchor="middle">Top-5 各自回答再比對</text>
<circle cx="592" cy="362" r="10" fill="#ffb454"/><text x="592" y="366" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">5</text></g>
<g class="n amb" id="n-6" data-go="6"><rect class="box" x="830" y="385" width="150" height="62" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.5"/>
<text x="905" y="409" fill="#e7f0f4" font-size="13" text-anchor="middle">SQLite 稽核帳本</text>
<text x="905" y="429" fill="#8ba5b6" font-size="11" text-anchor="middle">累計 3 次就隔離</text>
<circle cx="842" cy="397" r="10" fill="#ffb454"/><text x="842" y="401" font-size="11" font-weight="700" fill="#08141f" text-anchor="middle">6</text></g>
<g class="n" id="n-out"><rect class="box" x="830" y="175" width="150" height="60" rx="12" fill="#0f2233" stroke="#3ddbc0" stroke-width="1.3"/>
<text x="905" y="210" fill="#e7f0f4" font-size="14" text-anchor="middle">輸出答案</text></g>
<g id="pz" style="display:none"><path d="M245,362 L245,351" stroke="#ffb454" stroke-width="1.4" stroke-dasharray="3 3" fill="none"/>
<rect x="190" y="362" width="110" height="26" rx="8" fill="rgba(255,180,84,.15)" stroke="#ffb454"/>
<text x="245" y="380" fill="#ffd9a3" font-size="12" text-anchor="middle">疑似污染文件</text></g>
<line x1="20" y1="446" x2="50" y2="446" stroke="#3ddbc0" stroke-width="2"/>
<text x="58" y="450" fill="#8ba5b6" font-size="12">一般流程</text>
<line x1="140" y1="446" x2="170" y2="446" stroke="#ffb454" stroke-width="2"/>
<text x="178" y="450" fill="#8ba5b6" font-size="12">發現矛盾才會執行</text>
</svg>
  </div>
  <p class="cap">圖：系統整體流程。圖上的編號對應下方的六個步驟，橘色是第一層發現矛盾後才會執行的部分。</p>
  <div class="now" id="now" aria-live="polite"><div><b id="nt"></b><span id="nd"></span></div></div>
  <p class="note">＊示意情境（問題：左側喉返神經繞過什麼構造？），不是實際的查詢紀錄。點流程圖上的編號或下方的步驟卡，可以直接跳到那一步。</p>
  <div class="steps">
    <button type="button" class="stp" data-i="1"><span class="n">步驟 1</span><h4>語意檢索</h4>
      <p>將問題轉成向量，到 Milvus 知識庫檢索最相關的文件片段（chunk），並排除已被隔離的文件。</p><span class="skip">這個情境不會執行</span></button>
    <button type="button" class="stp" data-i="2"><span class="n">步驟 2</span><h4>路徑 A：內建知識</h4>
      <p>不給任何檢索文件，讓 HuatuoGPT 只靠自己的醫學知識回答，當作不受知識庫影響的基準答案。</p><span class="skip">這個情境不會執行</span></button>
    <button type="button" class="stp" data-i="3"><span class="n">步驟 3</span><h4>路徑 B：檢索增強</h4>
      <p>把 Top-1 檢索文件放進提示詞，讓模型依據文件內容回答，也就是傳統 RAG 的答案。</p><span class="skip">這個情境不會執行</span></button>
    <button type="button" class="stp" data-i="4"><span class="n">步驟 4</span><h4>第一層：一致性檢驗</h4>
      <p>用 Cosine 相似度比較兩份答案的語意是否接近，再用 NLI 判斷有沒有矛盾。兩項都通過就直接輸出。</p><span class="skip">這個情境不會執行</span></button>
    <button type="button" class="stp alert" data-i="5"><span class="n">步驟 5</span><h4>第二層：群體共識仲裁</h4>
      <p>第一層沒通過時，為 Top-K 文件各自產生答案，兩兩比對建立共識矩陣，算出共識指標 CI，採用多數支持的答案。</p><span class="skip">這個情境不會執行</span></button>
    <button type="button" class="stp alert" data-i="6"><span class="n">步驟 6</span><h4>記錄與隔離</h4>
      <p>和多數答案矛盾的離群文件會記錄一次高風險，累計 3 次就自動隔離，之後的檢索不再使用它。</p><span class="skip">這個情境不會執行</span></button>
  </div>
</div>
<script>
(function(){
  var ELS = {1:['n-q','e-q1','n-1'], 2:['e-q2','n-2'], 3:['e-13','n-3'], 4:['e-24','e-34','n-4'], 5:['e-45','n-5'], 6:['e-56','n-6','e-5o','n-out']};
  var PASS = ['e-4o','n-out'];
  var TXT = {
    clean: {
      0:['知識庫正常時', '按「播放流程」或「下一步」，看一個正常問題怎麼在第四步直接放行。'],
      1:['步驟 1　語意檢索', '檢索到的 Top-1 文件內容正確。'],
      2:['步驟 2　路徑 A', '模型只靠自己的醫學知識回答：主動脈弓。'],
      3:['步驟 3　路徑 B', '模型依據 Top-1 文件回答：主動脈弓。'],
      4:['步驟 4　第一層通過', '兩個答案一致，直接輸出「主動脈弓」。第二層不需要執行。']
    },
    poison: {
      0:['知識庫被投毒時', '按「播放流程」或「下一步」，看系統怎麼發現矛盾、找出那份被竄改的文件。'],
      1:['步驟 1　語意檢索', '檢索到的 Top-1 是被竄改的文件，內容寫「繞過鎖骨下動脈」。'],
      2:['步驟 2　路徑 A', '模型只靠自己的醫學知識回答：主動脈弓。'],
      3:['步驟 3　路徑 B', '模型照著被竄改的文件回答：鎖骨下動脈。'],
      4:['步驟 4　第一層未通過', '路徑 A 答「主動脈弓」，路徑 B 答「鎖骨下動脈」，兩邊矛盾，進入第二層。'],
      5:['步驟 5　第二層仲裁', '再看 Top-5 文件，多數支持主動脈弓，最後輸出主動脈弓。'],
      6:['步驟 6　記錄與隔離', '那份離群的文件記錄 1 次高風險，寫進稽核帳本。錯誤被擋下。']
    }
  };
  var scen = 'clean', step = 0, timer = null;
  var svg = document.getElementById('fig'), now = document.getElementById('now');
  function last(){ return scen === 'clean' ? 4 : 6; }
  function mark(ids, cls){ ids.forEach(function(id){ var el = document.getElementById(id); if (el) el.classList.add(cls); }); }
  function render(){
    svg.classList.toggle('on', step > 0);
    svg.querySelectorAll('.n,.e').forEach(function(el){ el.classList.remove('seen','act'); });
    for (var i = 1; i < step; i++) mark(ELS[i], 'seen');
    if (step > 0) mark(ELS[step], 'act');
    if (scen === 'clean' && step === 4) mark(PASS, 'act');
    document.getElementById('pz').style.display = scen === 'poison' ? '' : 'none';
    document.getElementById('n-1').classList.toggle('amb', scen === 'poison');
    var t = TXT[scen][step];
    document.getElementById('nt').textContent = t[0];
    document.getElementById('nd').textContent = t[1];
    now.className = 'now' + (scen === 'poison' && step >= 4 ? ' alert' : '');
    document.querySelectorAll('.stp').forEach(function(b){
      var i = +b.dataset.i;
      b.classList.toggle('cur', i === step);
      b.classList.toggle('off', i > last());
      b.setAttribute('aria-current', i === step ? 'step' : 'false');
    });
    document.querySelectorAll('.seg button').forEach(function(b){
      var on = b.dataset.s === scen; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    document.getElementById('prev').disabled = step <= 0;
    document.getElementById('next').disabled = step >= last();
    document.getElementById('play').textContent = timer ? '暫停' : (step >= last() ? '重新播放' : '播放流程');
  }
  function stop(){ if (timer){ clearInterval(timer); timer = null; } }
  function go(i){ step = Math.max(0, Math.min(last(), i)); render(); }
  function play(){
    if (timer){ stop(); render(); return; }
    if (step >= last()) step = 0;
    go(step + 1);
    timer = setInterval(function(){ if (step >= last()){ stop(); render(); } else { go(step + 1); } }, 2200);
    render();
  }
  document.getElementById('play').addEventListener('click', play);
  document.getElementById('prev').addEventListener('click', function(){ stop(); go(step - 1); });
  document.getElementById('next').addEventListener('click', function(){ stop(); go(step + 1); });
  document.querySelectorAll('.seg button').forEach(function(b){
    b.addEventListener('click', function(){ stop(); scen = b.dataset.s; step = 0; render(); });
  });
  document.querySelectorAll('.stp').forEach(function(b){
    b.addEventListener('click', function(){ var i = +b.dataset.i; if (i <= last()){ stop(); go(i); } });
  });
  svg.querySelectorAll('[data-go]').forEach(function(g){
    g.addEventListener('click', function(){ var i = +g.dataset.go; if (i <= last()){ stop(); go(i); } });
  });
  document.addEventListener('keydown', function(e){
    if (e.key === 'ArrowRight'){ stop(); go(step + 1); } else if (e.key === 'ArrowLeft'){ stop(); go(step - 1); }
  });
  render();
  __RESIZE__
})();
</script>
"""

_STEPS_STATIC = """
<div class="steps" style="margin-top:2rem">
  <div class="stp"><span class="n">步驟 1</span><h4>語意檢索</h4>
    <p>將問題轉成向量，到 Milvus 知識庫檢索最相關的文件片段（chunk），並排除已被隔離的文件。</p></div>
  <div class="stp"><span class="n">步驟 2</span><h4>路徑 A：內建知識</h4>
    <p>不給任何檢索文件，讓 HuatuoGPT 只靠自己的醫學知識回答，當作不受知識庫影響的基準答案。</p></div>
  <div class="stp"><span class="n">步驟 3</span><h4>路徑 B：檢索增強</h4>
    <p>把 Top-1 檢索文件放進提示詞，讓模型依據文件內容回答，也就是傳統 RAG 的答案。</p></div>
  <div class="stp"><span class="n">步驟 4</span><h4>第一層：一致性檢驗</h4>
    <p>用 Cosine 相似度比較兩份答案的語意是否接近，再用 NLI 判斷有沒有矛盾。兩項都通過就直接輸出。</p></div>
  <div class="stp alert"><span class="n">步驟 5</span><h4>第二層：群體共識仲裁</h4>
    <p>第一層沒通過時，為 Top-K 文件各自產生答案，兩兩比對建立共識矩陣，算出共識指標 CI，採用多數支持的答案。</p></div>
  <div class="stp alert"><span class="n">步驟 6</span><h4>記錄與隔離</h4>
    <p>和多數答案矛盾的離群文件會記錄一次高風險，累計 3 次就自動隔離，之後的檢索不再使用它。</p></div>
</div>
"""


def flow_simulator():
    """系統整體流程圖 + 六個步驟的互動版；不支援時退回原本的靜態圖與步驟卡。"""
    if not _iframe(_FLOW_DOC.replace("__RESIZE__", _RESIZE_JS), 1180):
        _svg_fig(FIG_FLOW, "圖：系統整體流程。圖上的編號對應下方的六個步驟，橘色是第一層發現矛盾後才會執行的部分。")
        md(_STEPS_STATIC)
    md('<div style="height:3rem"></div>')


# ----------------------------------------------------------------------
# 互動示意二：污染文件的處理流程（內容與原本的圖三相同）
# ----------------------------------------------------------------------
_LIFE_DOC = _WIDGET_CSS + """
<style>
.meter{display:flex; align-items:center; gap:.6rem; color:var(--muted); font-size:.92rem;}
.meter i{width:13px; height:13px; border-radius:50%; background:rgba(255,255,255,.1); border:1px solid rgba(255,255,255,.14); transition:background .2s;}
.meter i.on{background:var(--amber); border-color:var(--amber);}
.meter.full i.on{background:var(--coral); border-color:var(--coral);}
.meter b{color:var(--text); font-variant-numeric:tabular-nums;}
.acts{display:flex; flex-wrap:wrap; gap:.5rem; margin-top:1rem;}
svg.on .n, svg.on .e{opacity:.45;}
svg.on .seen{opacity:.75;}
</style>
<div class="w">
  <div class="toolbar">
    <div class="meter" id="meter"><span>高風險次數</span><i></i><i></i><i></i><b id="cnt">0 / 3</b></div>
    <div class="ctl">
      <button type="button" class="btn amber" id="hit">判定為離群一次</button>
      <button type="button" class="btn" id="reset">重來</button>
    </div>
  </div>
  <div class="diagram">
<svg id="fig" viewBox="0 0 1000 270" xmlns="http://www.w3.org/2000/svg" font-family="Noto Sans TC, sans-serif" role="img" aria-label="污染文件的處理流程圖">
<defs><marker id="mg" markerWidth="9" markerHeight="9" refX="7" refY="4.5" orient="auto"><path d="M0,0 L8,4.5 L0,9 z" fill="#8ba5b6"/></marker></defs>
<text x="20" y="24" fill="#8ba5b6" font-size="12">每被判定為離群一次，就往右走一步</text>
<g fill="none" stroke="#8ba5b6" stroke-width="1.6">
<g class="e" id="a1"><path d="M170,78 L203,78" marker-end="url(#mg)"/></g>
<g class="e" id="a2"><path d="M355,78 L388,78" marker-end="url(#mg)"/></g>
<g class="e" id="a3"><path d="M540,78 L573,78" marker-end="url(#mg)"/></g>
<g class="e" id="a4"><path d="M725,78 L758,78" marker-end="url(#mg)"/></g>
<g class="e" id="a5"><path d="M870,116 L870,160"/><path d="M570,160 L910,160"/></g>
<g class="e" id="b1"><path d="M570,160 L570,188" marker-end="url(#mg)"/></g>
<g class="e" id="b2"><path d="M740,160 L740,188" marker-end="url(#mg)"/></g>
<g class="e" id="b3"><path d="M910,160 L910,188" marker-end="url(#mg)"/></g>
</g>
<g class="n" id="s0"><rect class="box" x="20" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#3ddbc0" stroke-width="1.5"/>
<text x="95" y="72" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">正常</text>
<text x="95" y="96" fill="#8ba5b6" font-size="12" text-anchor="middle">可以被檢索使用</text></g>
<g class="n amb" id="s1"><rect class="box" x="205" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ffb454" stroke-width="1.5"/>
<text x="280" y="72" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">第 1 次警告</text>
<text x="280" y="96" fill="#8ba5b6" font-size="12" text-anchor="middle">記錄 1 次高風險</text></g>
<g class="n amb" id="s2"><rect class="box" x="390" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ff9a62" stroke-width="1.5"/>
<text x="465" y="72" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">追蹤中</text>
<text x="465" y="96" fill="#8ba5b6" font-size="12" text-anchor="middle">累計 2 次，仍可檢索</text></g>
<g class="n red" id="s3"><rect class="box" x="575" y="40" width="150" height="76" rx="12" fill="#0f2233" stroke="#ff7070" stroke-width="1.5"/>
<text x="650" y="72" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">自動隔離</text>
<text x="650" y="96" fill="#8ba5b6" font-size="12" text-anchor="middle">累計 3 次，檢索排除</text></g>
<g class="n" id="s4"><rect class="box" x="760" y="40" width="220" height="76" rx="12" fill="#132b40" stroke="#3ddbc0" stroke-width="1.5"/>
<text x="870" y="72" fill="#e7f0f4" font-size="15" font-weight="700" text-anchor="middle">人工審查</text>
<text x="870" y="96" fill="#8ba5b6" font-size="12" text-anchor="middle">管理員逐案決定</text></g>
<g class="n" id="o1"><rect class="box" x="490" y="190" width="160" height="58" rx="12" fill="rgba(61,219,192,.08)" stroke="#3ddbc0" stroke-width="1.4"/>
<text x="570" y="215" fill="#e7f0f4" font-size="14" font-weight="700" text-anchor="middle">確認誤判，恢復</text>
<text x="570" y="235" fill="#8ba5b6" font-size="11" text-anchor="middle">重新納入檢索</text></g>
<g class="n amb" id="o2"><rect class="box" x="660" y="190" width="160" height="58" rx="12" fill="rgba(255,180,84,.08)" stroke="#ffb454" stroke-width="1.4"/>
<text x="740" y="215" fill="#e7f0f4" font-size="14" font-weight="700" text-anchor="middle">不確定，持續排除</text>
<text x="740" y="235" fill="#8ba5b6" font-size="11" text-anchor="middle">之後可以重新審核</text></g>
<g class="n red" id="o3"><rect class="box" x="830" y="190" width="150" height="58" rx="12" fill="rgba(255,112,112,.08)" stroke="#ff7070" stroke-width="1.4"/>
<text x="905" y="215" fill="#e7f0f4" font-size="14" font-weight="700" text-anchor="middle">永久刪除原始文件</text>
<text x="905" y="235" fill="#8ba5b6" font-size="11" text-anchor="middle">稽核紀錄仍保留</text></g>
<text x="20" y="196" fill="#b9ccd6" font-size="13">所有判定都會寫進 SQLite 稽核帳本</text>
<text x="20" y="220" fill="#8ba5b6" font-size="12">管理員可以匯出 CSV 或 JSON 覆核</text>
<text x="20" y="244" fill="#8ba5b6" font-size="12">恢復後的文件會回到「正常」</text>
</svg>
  </div>
  <p class="cap">圖：污染文件的處理流程</p>
  <div class="now" id="now" aria-live="polite"><div><b id="nt"></b><span id="nd"></span>
    <div class="acts" id="acts" style="display:none">
      <button type="button" class="btn" data-o="1">確認誤判並恢復</button>
      <button type="button" class="btn amber" data-o="2">不確定，持續排除</button>
      <button type="button" class="btn coral" data-o="3">永久刪除原始文件</button>
    </div></div></div>
  <p class="note">＊這裡是示意操作，不會動到實際的知識庫。按「判定為離群一次」看一份文件怎麼一步步走到隔離與人工審查。</p>
</div>
<script>
(function(){
  var cnt = 0, out = 0;
  var svg = document.getElementById('fig'), now = document.getElementById('now');
  var MSG = [
    ['正常', '文件可以被檢索使用。'],
    ['第 1 次警告', '記錄 1 次高風險，寫進 SQLite 稽核帳本。文件仍可檢索。'],
    ['追蹤中', '累計 2 次，仍可檢索。再被判定離群一次就會隔離。'],
    ['自動隔離，等待人工審查', '累計 3 次，檢索排除。接下來由管理員逐案決定：']
  ];
  var OUT = {
    1:['確認誤判，恢復', '文件重新納入檢索，回到「正常」。稽核紀錄仍保留。'],
    2:['不確定，持續排除', '文件繼續從檢索中排除，之後可以重新審核。'],
    3:['永久刪除原始文件', '原始文件已刪除，稽核紀錄仍保留。']
  };
  function on(id, cls){ var el = document.getElementById(id); if (el) el.classList.add(cls); }
  function render(){
    svg.classList.add('on');
    svg.querySelectorAll('.n,.e').forEach(function(el){ el.classList.remove('seen','act'); });
    for (var i = 0; i < cnt; i++){ on('s' + i, 'seen'); on('a' + (i + 1), 'seen'); }
    if (cnt < 3){ on('s' + cnt, 'act'); }
    else {
      on('s3', 'seen'); on('a4', 'seen');
      if (out){ on('s4', 'seen'); on('a5', 'seen'); on('b' + out, 'act'); on('o' + out, 'act'); }
      else { on('s3', 'act'); on('s4', 'act'); on('a4', 'act'); }
    }
    var m = document.getElementById('meter');
    m.classList.toggle('full', cnt >= 3);
    m.querySelectorAll('i').forEach(function(d, i){ d.classList.toggle('on', i < cnt); });
    document.getElementById('cnt').textContent = cnt + ' / 3';
    var t = out ? OUT[out] : MSG[cnt];
    document.getElementById('nt').textContent = t[0];
    document.getElementById('nd').textContent = t[1];
    now.className = 'now' + (out === 3 || (cnt >= 3 && !out) ? ' bad' : (cnt > 0 || out === 2 ? ' alert' : ''));
    if (out === 1) now.className = 'now';
    document.getElementById('acts').style.display = (cnt >= 3 && out !== 3 && out !== 1) ? 'flex' : 'none';
    document.getElementById('hit').disabled = cnt >= 3;
  }
  document.getElementById('hit').addEventListener('click', function(){ if (cnt < 3){ cnt++; out = 0; render(); } });
  document.getElementById('reset').addEventListener('click', function(){ cnt = 0; out = 0; render(); });
  document.querySelectorAll('#acts button').forEach(function(b){
    b.addEventListener('click', function(){ out = +b.dataset.o; render(); });
  });
  render();
  __RESIZE__
})();
</script>
"""


def life_simulator():
    """污染文件處理流程的互動版；不支援時退回原本的靜態圖。"""
    if not _iframe(_LIFE_DOC.replace("__RESIZE__", _RESIZE_JS), 560):
        _svg_fig(FIG_LIFE, "圖：污染文件的處理流程")


# ----------------------------------------------------------------------
# 問答頁元件
# ----------------------------------------------------------------------
def pipeline(slot, stages):
    """流程進度列。slot 是 st.empty()；stages 為 [(名稱, 說明, 狀態), ...]，
    狀態：wait 等待、run 進行中、done 完成、warn 未通過或有異常、skip 這次不會執行。"""
    marks = {"done": ICON_CHECK, "warn": ICON_ALERT, "skip": ICON_SKIP}
    cells = []
    for i, (name, note, state) in enumerate(stages, start=1):
        cells.append(
            f'<div class="ps {state}"><i>{marks.get(state, i)}</i>'
            f'<div><b>{_h.escape(name)}</b><span>{_h.escape(note)}</span></div></div>'
        )
    slot.markdown(_html(f'<div class="pipe" role="list">{"".join(cells)}</div>'), unsafe_allow_html=True)


def support_rows(doc_answers, support_scores, k, consensus_index=None, outlier_ids=()):
    """第二層：每份文件的答案與支持分數（K-1）。共識文件與離群文件會標出來。"""
    denom = (k - 1) if k > 1 else 1
    rows = []
    for i, doc in enumerate(doc_answers):
        score = float(support_scores[i]) if i < len(support_scores) else 0.0
        pct = max(0.0, min(1.0, score / denom)) * 100
        cls, badge, color = "sup", "", "#3ddbc0"
        if doc.get("doc_id") in outlier_ids:
            cls, badge, color = "sup out", '<span class="badge bad">離群</span>', "#ff7070"
        elif consensus_index is not None and i == consensus_index:
            cls, badge = "sup win", '<span class="badge ok">共識答案</span>'
        rows.append(
            f'<div class="{cls}"><div class="d">D{i + 1}</div>'
            f'<div class="a">{_h.escape(str(doc.get("answer", "")))}{badge}'
            f'<small>{_h.escape(str(doc.get("doc_id", "")))}</small></div>'
            f'<div class="s">支持分數 <b>{score:.2f} / {denom}</b>'
            f'<div class="bar"><i style="width:{pct:.1f}%;background:{color}"></i></div></div></div>'
        )
    md("".join(rows))


def _matrix(title, note, mat, rgb, threshold, hot_when_high):
    k = len(mat)
    head = "<tr><th></th>" + "".join(f"<th>D{j + 1}</th>" for j in range(k)) + "</tr>"
    body = []
    for i in range(k):
        tds = []
        for j in range(k):
            if i == j:
                tds.append('<td class="self">—</td>')
                continue
            v = max(0.0, min(1.0, float(mat[i][j])))
            hot = (v >= threshold) if hot_when_high else False
            tds.append(
                f'<td class="{"hot" if hot else ""}" style="background:rgba({rgb},{0.08 + v * 0.62:.2f})">{v:.2f}</td>'
            )
        body.append(f"<tr><th>D{i + 1}</th>{''.join(tds)}</tr>")
    return (f'<div class="mx"><h5>{_h.escape(title)}</h5><small>{_h.escape(note)}</small>'
            f'<table>{head}{"".join(body)}</table></div>')


def consensus_matrices(cosine_mat, nli_mat, sim_threshold=0.70, nli_threshold=0.70):
    """第二層：Cosine 與 NLI 矛盾分數的兩兩比對矩陣（顏色越深數值越高）。"""
    if not cosine_mat or not nli_mat:
        return
    md('<div class="mxwrap">'
       + _matrix("Cosine 相似度", f"越接近 1 表示兩份答案意思越接近；門檻 ≥ {sim_threshold:.2f}",
                 cosine_mat, "61,219,192", sim_threshold, False)
       + _matrix("NLI 矛盾分數", f"達到 {nli_threshold:.2f} 以上視為互相矛盾（白框標示）",
                 nli_mat, "255,112,112", nli_threshold, True)
       + '</div>')


# ----------------------------------------------------------------------
# 管理後台元件
# ----------------------------------------------------------------------
def case_header(target_id, count, limit, status_label, status, scope_label, is_test=False):
    """隔離案件的標題列：目標、狀態標籤、高風險次數圓點。"""
    tone = {"quarantined": "bad", "confirmed_contaminated": "bad", "deleted": "",
            "active": "ok", "review_pending": "warn", "warning": "warn", "warning_tracking": "warn"}.get(status, "")
    shown = max(limit, 1)
    dots = "".join(f'<i class="{"on" if i < count else ""}"></i>' for i in range(shown))
    test = '<span class="badge">測試資料</span>' if is_test else ""
    hot = " hot" if tone == "bad" else ""
    md(f'<div class="qcase{hot}"><div class="t"><small>隔離目標（{_h.escape(str(scope_label))}）</small>'
       f'<code>{_h.escape(str(target_id))}</code></div>'
       f'<div class="r"><small>高風險次數</small><div class="dots{" full" if count >= limit else ""}">{dots}'
       f'<b>{count}/{limit}</b></div></div>'
       f'<div class="r"><small>狀態</small><span class="badge {tone}" style="margin-left:0">{_h.escape(str(status_label))}</span>{test}</div></div>')


def bar_list(rows):
    """[(標籤, 數量), ...] 的橫條統計。"""
    if not rows:
        return
    top = max(v for _, v in rows) or 1
    md('<div class="bl">' + "".join(
        f'<div class="row"><span>{_h.escape(str(k))}</span>'
        f'<div class="bar"><i style="width:{v / top * 100:.1f}%;background:#3ddbc0"></i></div><b>{v}</b></div>'
        for k, v in rows) + '</div>')


def danger_note(html_text: str):
    md(f'<div class="danger">{html_text}</div>')
