import base64
import io
from datetime import datetime
import json
import re
import time
import uuid
from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader
from supabase import create_client

from settings import sett

BASE = Path(__file__).parent
DOCS = BASE / "docs"
CHATS = BASE / "chats"
DOCS.mkdir(exist_ok=True)
CHATS.mkdir(exist_ok=True)
AVATARS = BASE / "avatars"
AVATARS.mkdir(exist_ok=True)
LOGO = str(BASE / "logo.png")
LOGO_B64 = base64.b64encode(Path(LOGO).read_bytes()).decode()

st.set_page_config(page_title="LionDoc", page_icon=LOGO, layout="wide")
st.markdown("""<style>
.stApp{background:radial-gradient(900px 420px at 75% -10%,rgba(239,68,68,.17),transparent),#0d0b0b}
#MainMenu,footer{visibility:hidden}
header[data-testid=stHeader]{background:transparent}
.block-container{padding-top:2.2rem;max-width:880px}
section[data-testid=stSidebar]{background:#090707;border-right:1px solid #2c2423}
.tile{background:#fff;border-radius:14%;padding:11%;display:grid;place-items:center;box-shadow:0 14px 40px rgba(0,0,0,.55)}
.tile img{width:100%;height:100%;object-fit:contain}
.hero{text-align:center;margin:2.2rem 0 1.6rem}
.hero .tile{margin:0 auto 1.2rem}
.hero h1{font-family:Georgia,serif;font-weight:600;font-size:2.5rem;margin:0 0 .4rem;background:linear-gradient(90deg,#f3eeed,#f87171);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{color:#a09390;margin:0}
.herocard{background:linear-gradient(160deg,#1c1010,#0b0909);border:1px solid #2c2423;border-radius:26px;padding:2.4rem;height:100%;box-shadow:0 20px 60px rgba(239,68,68,.12)}
.herocard h1{font-family:Georgia,serif;font-weight:600;font-size:2.3rem;line-height:1.1;margin:1.4rem 0 .8rem}
.herocard h1 span{color:#ef4444}
.herocard p{color:#c9bcb9}
.herocard ul{list-style:none;padding:0;margin:1.4rem 0 0}
.herocard li{margin:.5rem 0;color:#e9dedc}
.herocard li:before{content:"✓";color:#f87171;background:rgba(239,68,68,.18);border-radius:50%;display:inline-block;width:22px;height:22px;text-align:center;margin-right:10px;font-size:13px;line-height:22px}
.stButton>button,.stDownloadButton>button{border-radius:13px;font-weight:600;border:1px solid #2c2423;transition:all .18s}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#ef4444;transform:translateY(-1px)}
.stButton>button[kind=primary],[data-testid=stBaseButton-primary]{background:linear-gradient(135deg,#d62828,#ef4444)!important;border:0!important;color:#fff!important;box-shadow:0 8px 22px rgba(239,68,68,.28)}
[data-testid=stChatMessage]{background:#171313;border:1px solid #2c2423;border-radius:18px;padding:14px 18px}
[data-testid=stChatMessage]:has([data-testid=stChatMessageAvatarUser]){background:#271616}
[data-testid=stChatInput]{border-radius:18px;border:1px solid #2c2423}
.chip{display:inline-block;background:#2a1717;border:1px solid #3d2323;border-radius:99px;padding:2px 11px;font-size:12.5px;margin:8px 6px 0 0;color:#f3eeed}
.sbname{font-weight:700;margin:.6rem 0 0}.sbmail{color:#a09390;font-size:.85rem;margin-bottom:.8rem;overflow:hidden;text-overflow:ellipsis}

[data-testid=stToolbar],[data-testid=stDecoration],[data-testid=stStatusWidget],.stDeployButton,#MainMenu{display:none!important}
.block-container{max-width:1080px}
.st-key-nav{position:sticky;top:0;z-index:50;background:rgba(13,11,11,.88);backdrop-filter:blur(12px);border-bottom:1px solid #2c2423;padding:.45rem 0;margin-bottom:.6rem}
.st-key-nav button[kind=secondary],.st-key-nav [data-testid=stBaseButton-secondary]{background:transparent;border:0;box-shadow:none;color:#a09390}
.st-key-nav button[kind=secondary]:hover{color:#f3eeed;transform:none}
.brandrow{display:flex;align-items:center;gap:10px;font-weight:800;font-size:1.3rem}
.pill{display:inline-flex;align-items:center;gap:8px;background:#2a1717;border:1px solid #3d2323;border-radius:99px;padding:5px 14px;font-size:.85rem;color:#c9bcb9;margin-bottom:1.1rem;animation:up .7s both}
.pill i{width:8px;height:8px;border-radius:50%;background:#ef4444;animation:glow 1.6s infinite}
.lh1{font-family:Georgia,serif;font-weight:600;font-size:3.5rem;line-height:1.05;margin:0 0 1rem;animation:up .8s .1s both}
.lh1 em{font-style:normal;background:linear-gradient(90deg,#ef4444,#f87171,#ef4444);background-size:200% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shine 5s linear infinite}
.lead{color:#a09390;font-size:1.1rem;max-width:480px;margin:0 0 1.4rem;animation:up .8s .2s both}
.types{margin-top:1rem;color:#a09390;font-size:.85rem}
.types b{border:1px solid #2c2423;background:#171313;border-radius:8px;padding:2px 10px;margin-left:8px;color:#f3eeed}
.stage{position:relative;padding:10px 0 70px;display:grid;place-items:center}
.lion{width:min(270px,70%);background:#fff;border-radius:42px;padding:24px;box-shadow:0 20px 60px rgba(239,68,68,.25);animation:float 5s ease-in-out infinite}
.lionimg{width:min(270px,70%);height:auto;display:block;animation:float 5s ease-in-out infinite;filter:drop-shadow(0 20px 40px rgba(239,68,68,.3))}
.demo{position:absolute;left:0;right:0;bottom:0;background:#171313;border:1px solid #2c2423;border-radius:18px;padding:14px;font-size:.88rem;box-shadow:0 14px 40px rgba(0,0,0,.5)}
.demo .tag{font-size:.68rem;letter-spacing:.07em;text-transform:uppercase;color:#a09390;margin-bottom:8px}
.qb{background:#2a1717;border-radius:12px 12px 4px 12px;padding:8px 12px;width:fit-content;margin-left:auto}
.typed{display:block;overflow:hidden;white-space:nowrap;width:0;font:13px ui-monospace,Consolas,monospace;border-right:2px solid #f87171;animation:typing 13s steps(40) infinite}
.ab{margin-top:10px;border:1px solid #2c2423;border-radius:12px 12px 12px 4px;padding:9px 12px;font-family:Georgia,serif;opacity:0;animation:ans 13s infinite}
.src{display:inline-block;margin-top:6px;background:#2a1717;border-radius:99px;padding:2px 10px;font:12px system-ui,sans-serif}
.kick{color:#ef4444;font-weight:700;font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;margin-top:3.2rem}
.h2{font-family:Georgia,serif;font-weight:600;font-size:2.3rem;line-height:1.15;margin:.3rem 0 .6rem}
.subt{color:#a09390;margin:0 0 1.6rem;max-width:540px}
.fgrid,.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.fcard{background:#171313;border:1px solid #2c2423;border-radius:20px;padding:22px;transition:all .25s}
.fcard:hover{transform:translateY(-6px);border-color:#ef4444;box-shadow:0 18px 40px rgba(239,68,68,.15)}
.fcard i{font-style:normal;font-size:24px;display:grid;place-items:center;width:50px;height:50px;border-radius:14px;background:#2a1717;margin-bottom:12px}
.fcard h3,.step h3{margin:0 0 6px;font-size:1.1rem}
.fcard p,.step p{margin:0;color:#a09390;font-size:.92rem}
.step{border:1px dashed #3a2c2b;border-radius:20px;padding:22px}
.step b{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:linear-gradient(135deg,#d62828,#ef4444);margin-bottom:10px}
.band{margin:3.2rem 0 .8rem;border-radius:26px;padding:3rem 1.5rem;text-align:center;background:radial-gradient(500px 240px at 20% 0,rgba(255,255,255,.14),transparent),linear-gradient(135deg,#1a0f0f,#8f1414 60%,#d62828)}
.band h2{font-family:Georgia,serif;font-weight:600;font-size:2rem;margin:0 0 .5rem;color:#fff}
.band p{margin:0;color:#f6d3d0}
.foot{border-top:1px solid #2c2423;margin-top:2.5rem;padding:1.4rem 0;color:#a09390;font-size:.85rem;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
@keyframes up{from{opacity:0;transform:translateY(22px)}}
@keyframes float{50%{transform:translateY(-14px) rotate(-1.5deg)}}
@keyframes glow{50%{opacity:.4}}
@keyframes shine{to{background-position:200% 0}}
@keyframes typing{0%{width:0}16%{width:40ch}92%{width:40ch}100%{width:0}}
@keyframes ans{0%,20%{opacity:0;transform:translateY(8px)}28%,92%{opacity:1;transform:none}100%{opacity:0}}
@media(max-width:800px){.fgrid,.steps{grid-template-columns:1fr}.lh1{font-size:2.5rem}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.typed{width:40ch}.ab{opacity:1}}
</style>""", unsafe_allow_html=True)

ss = st.session_state
for k, v in {"page": "home", "view": "chat", "user": None, "chats": {}, "active": None, "docs": [], "up_key": 0}.items():
    ss.setdefault(k, v)
if "sb" not in ss:
    ss.sb = create_client(sett.supabase_url, sett.supabase_key)


@st.cache_resource(show_spinner="Starting LionDoc...")
def get_rag():
    import rag
    return rag


@st.cache_resource
def tile_uri(px):
    S = px * 2  # drawn at 2x so it stays sharp
    pad = int(S * (0.17 if px >= 80 else 0.10))
    t = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(t).rounded_rectangle((0, 0, S - 1, S - 1), int(S * 0.14), fill="white")
    lg = Image.open(LOGO).convert("RGBA")
    k = min((S - 2 * pad) / lg.width, (S - 2 * pad) / lg.height)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    t.alpha_composite(lg, ((S - lg.width) // 2, (S - lg.height) // 2))
    buf = io.BytesIO()
    t.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def tile(px):
    return f'<img src="{tile_uri(px)}" width="{px}" height="{px}" style="display:block">'


def chips(sources):
    return "".join(f'<span class="chip">📄 {s}</span>' for s in sources)


def stream(text):
    for w in text.split(" "):
        yield w + " "
        time.sleep(0.02)


def path():
    return CHATS / (re.sub(r"\W+", "_", ss.user["email"]) + ".json")


def save():
    try:
        path().write_text(json.dumps({"chats": ss.chats, "active": ss.active}), encoding="utf-8")
    except Exception:
        pass


def new_chat():
    cid = uuid.uuid4().hex[:8]
    ss.chats[cid] = {"title": "New chat", "msgs": []}
    ss.active = cid


def sign_in(name, email, u=None):
    ss.user = {"name": name, "email": email, "id": str(getattr(u, "id", "") or re.sub(r"\W+", "_", email))}
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        ss.chats, ss.active = data["chats"], data["active"]
    except Exception:
        ss.chats, ss.active = {}, None
    if ss.active not in ss.chats:
        new_chat()
    st.rerun()


def export_md(chat):
    out = []
    for m in chat["msgs"]:
        src = f"\n\n_Sources: {', '.join(m['sources'])}_" if m.get("sources") else ""
        out.append(f"**{'You' if m['role'] == 'user' else 'LionDoc'}:** {m['content']}{src}")
    return f"# {chat['title']}\n\n" + "\n\n".join(out)


def login_view():
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(
            f'<div class="herocard">{tile(120)}'
            '<h1>Ask your documents.<br><span>Get real answers.</span></h1>'
            '<p>Upload PDFs and notes, then chat with them. Every answer comes from your own files.</p>'
            '<ul><li>Answers only from your documents</li><li>Sources shown with every reply</li>'
            '<li>Your chats are saved to your account</li></ul></div>', unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.subheader("Welcome to LionDoc")
            tab_in, tab_up = st.tabs(["Log in", "Sign up"])
            with tab_in:
                with st.form("login"):
                    email = st.text_input("Email", placeholder="you@example.com")
                    pw = st.text_input("Password", type="password")
                    go = st.form_submit_button("Log in", type="primary", use_container_width=True)
                if go:
                    if not email or len(pw) < 6:
                        st.error("Enter your email and a password of at least 6 characters.")
                    else:
                        try:
                            res = ss.sb.auth.sign_in_with_password({"email": email, "password": pw})
                            sign_in((res.user.user_metadata or {}).get("full_name") or email, email, res.user)
                        except Exception as e:
                            st.error(str(e))
            with tab_up:
                with st.form("signup"):
                    name = st.text_input("Full name")
                    email2 = st.text_input("Email", key="su_e", placeholder="you@example.com")
                    pw2 = st.text_input("Password", type="password", key="su_p", help="At least 6 characters")
                    go2 = st.form_submit_button("Create account", type="primary", use_container_width=True)
                if go2:
                    if not name or not email2 or len(pw2) < 6:
                        st.error("Enter your name, email and a password of at least 6 characters.")
                    else:
                        try:
                            res = ss.sb.auth.sign_up({"email": email2, "password": pw2,
                                                      "options": {"data": {"full_name": name}}})
                            if res.session:
                                sign_in(name, email2, res.user)
                            else:
                                st.success("Account created. Check your email to confirm, then log in.")
                        except Exception as e:
                            st.error(str(e))


def chat_view():
    rag = get_rag()
    chat = ss.chats[ss.active]
    msgs = chat["msgs"]

    with st.sidebar:
        st.markdown(tile(64) + f'<div class="sbname">{ss.user["name"]}</div>'
                    f'<div class="sbmail">{ss.user["email"]}</div>', unsafe_allow_html=True)
        m1, m2 = st.columns(2)
        m1.button("💬 Chat", key="m_chat", use_container_width=True,
                  type="primary" if ss.view == "chat" else "secondary", on_click=lambda: ss.update(view="chat"))
        m2.button("📁 Files", key="m_files", use_container_width=True,
                  type="primary" if ss.view == "files" else "secondary", on_click=lambda: ss.update(view="files"))
        if st.button("＋ New chat", use_container_width=True):
            new_chat(); ss.view = "chat"; save(); st.rerun()
        st.caption("CHATS")
        for cid in reversed(list(ss.chats)):
            label = ("▸ " if cid == ss.active else "") + ss.chats[cid]["title"][:30]
            if st.button(label, key=f"c{cid}", use_container_width=True):
                ss.active = cid; ss.view = "chat"; save(); st.rerun()
        if msgs:
            c1, c2 = st.columns(2)
            c1.download_button("Export", export_md(chat), "liondoc-chat.md", "text/markdown",
                               use_container_width=True)
            if c2.button("Delete", use_container_width=True):
                del ss.chats[ss.active]
                ss.active = next(iter(ss.chats), None)
                if ss.active is None:
                    new_chat()
                save(); st.rerun()
        st.divider()
        st.caption("DOCUMENTS")
        if ss.get("flash"):
            st.success(ss.pop("flash"))
        files = st.file_uploader("PDF, TXT or MD", type=["pdf", "txt", "md"],
                                 accept_multiple_files=True, key=f"up{ss.up_key}")
        if files and st.button("Add to LionDoc", type="primary", use_container_width=True):
            notes = []
            with st.spinner("Reading and indexing..."):
                for f in files:
                    (DOCS / ss.user["id"]).mkdir(exist_ok=True)
                    dest = DOCS / ss.user["id"] / Path(f.name).name
                    dest.write_bytes(f.getbuffer())
                    try:
                        n = rag.ingest_file(dest, owner=ss.user["id"])
                    except Exception as e:
                        notes.append(f"{f.name}: failed ({type(e).__name__})")
                        continue
                    if n:
                        ss.docs = [d for d in ss.docs if d[0] != dest.name] + [(dest.name, n)]
                        notes.append(f"{dest.name}: {n} parts")
                    else:
                        notes.append(f"{dest.name}: no text found (scanned PDF?)")
            ss.up_key += 1
            ss.flash = "  \n".join(notes)
            st.rerun()
        for name, n in ss.docs:
            st.caption(f"📄 {name} · {n} parts")
        st.divider()
        if st.button("Log out", use_container_width=True):
            try:
                ss.sb.auth.sign_out()
            except Exception:
                pass
            ss.user, ss.chats, ss.active, ss.docs, ss.page = None, {}, None, [], "home"; ss.view = "chat"
            st.rerun()

    topbar()
    if ss.view == "files":
        files_view(rag)
        return
    if ss.view == "profile":
        profile_view()
        return
    if ss.pop("regen", False) and len(msgs) >= 2 and msgs[-1]["role"] == "assistant":
        ss.pending = msgs[-2]["content"]
        del msgs[-2:]
    prompt = st.chat_input("Ask anything about your documents") or ss.pop("pending", None)

    if not msgs and not prompt:
        first = ss.user["name"].split()[0]
        st.markdown(f'<div class="hero">{tile(92)}<h1>Hi {first}, what would you like to know?</h1>'
                    '<p>Add a document in the sidebar, then ask anything about it.</p></div>',
                    unsafe_allow_html=True)
        ideas = ["📝 Summarize this document", "🔑 List the key terms and meanings",
                 "❓ What questions can this answer?", "📌 Give me the main takeaways"]
        cols = st.columns(2)
        for i, t in enumerate(ideas):
            cols[i % 2].button(t, key=f"s{i}", use_container_width=True,
                               on_click=lambda t=t: ss.update(pending=t.split(" ", 1)[1]))

    initial = "🧑"
    for i, m in enumerate(msgs):
        with st.chat_message(m["role"], avatar="🦁" if m["role"] == "assistant" else initial):
            st.markdown(m["content"])
            if m.get("sources"):
                st.markdown(chips(m["sources"]), unsafe_allow_html=True)
            if m["role"] == "assistant" and hasattr(st, "feedback"):
                st.feedback("thumbs", key=f"fb{ss.active}{i}")
    if msgs and msgs[-1]["role"] == "assistant" and not prompt:
        st.button("↻ Regenerate answer", on_click=lambda: ss.update(regen=True))

    if prompt:
        if not msgs:
            chat["title"] = prompt[:40]
        msgs.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=initial):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🦁"):
            with st.spinner("Thinking..."):
                out = rag.ask(prompt, owner=ss.user["id"])
            st.write_stream(stream(out["answer"]))
            if out["sources"]:
                st.markdown(chips(out["sources"]), unsafe_allow_html=True)
        msgs.append({"role": "assistant", "content": out["answer"], "sources": out["sources"]})
        save()
        st.rerun()



FEATS = [
    ("🎯", "Answers from your files", "The bot uses only what is in your documents. If it is not there, it says it does not know."),
    ("📄", "Sources on every reply", "See which file each answer came from, so you can check it in seconds."),
    ("⚡", "Fast meaning-based search", "Finds the right passage even when your words differ from the document's."),
    ("🗂️", "Many chats, one place", "Keep separate conversations, export any chat and pick up where you left off."),
    ("🔐", "Your own account", "Sign up and log in securely. Your chats are saved to your profile."),
    ("📱", "Works in any browser", "Open it on desktop or phone with nothing to install."),
]
STEPS = [
    ("Add a document", "Upload a PDF, TXT or Markdown file. LionDoc reads it and gets it ready to search."),
    ("Ask a question", "Type it the way you would ask a colleague. No special keywords needed."),
    ("Get a sourced answer", "Read a clear answer with the file it came from, then ask a follow-up."),
]


def go(page):
    ss.page = page


def navbar():
    with st.container(key="nav"):
        a, _, c, d, e = st.columns([2.4, 3, 0.9, 1, 1.4], vertical_alignment="center")
        a.markdown(f'<div class="brandrow">{tile(38)}<span>LionDoc</span></div>', unsafe_allow_html=True)
        c.button("Home", key="n1", use_container_width=True, on_click=go, args=("home",))
        d.button("Log in", key="n2", use_container_width=True, on_click=go, args=("login",))
        e.button("Get started", key="n3", type="primary", use_container_width=True, on_click=go, args=("login",))


def landing_view():
    L, R = st.columns([1.1, 0.9], gap="large", vertical_alignment="center")
    with L:
        st.markdown(
            '<div class="pill"><i></i>Chat with your own documents</div>'
            '<h1 class="lh1">Ask your documents.<br><em>Get real answers.</em></h1>'
            '<p class="lead">Upload PDFs and notes, then ask in plain language. LionDoc answers only from your files '
            'and shows exactly where each answer came from.</p>', unsafe_allow_html=True)
        b, _ = st.columns([1.3, 1])
        b.button("Start for free →", key="h1", type="primary", use_container_width=True, on_click=go, args=("login",))
        st.markdown('<div class="types">Works with <b>PDF</b><b>TXT</b><b>MD</b></div>', unsafe_allow_html=True)
    with R:
        st.markdown(
            f'<div class="stage"><img class="lionimg" src="{tile_uri(300)}">'
            '<div class="demo"><div class="tag">Live demo</div>'
            '<div class="qb"><span class="typed">What are the key findings in the report?</span></div>'
            '<div class="ab">Revenue grew 18% last year, and the report recommends expanding into two new regions.'
            '<br><span class="src">📄 annual-report.pdf</span></div></div></div>', unsafe_allow_html=True)

    st.markdown('<div class="kick">Features</div><div class="h2">Everything you need to trust the answer</div>'
                '<p class="subt">Built for people who read a lot and want facts, not guesses.</p>'
                '<div class="fgrid">' + "".join(f'<div class="fcard"><i>{i}</i><h3>{t}</h3><p>{d}</p></div>'
                                                for i, t, d in FEATS) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="kick">How it works</div><div class="h2">From file to answer in three steps</div>'
                '<p class="subt">No setup beyond signing up.</p><div class="steps">'
                + "".join(f'<div class="step"><b>{n}</b><h3>{t}</h3><p>{d}</p></div>'
                          for n, (t, d) in enumerate(STEPS, 1)) + '</div>', unsafe_allow_html=True)
    st.markdown('<div class="band"><h2>Ready to put your documents to work?</h2>'
                '<p>Create a free account and ask your first question in under a minute.</p></div>',
                unsafe_allow_html=True)
    _, m, _ = st.columns([1, 1, 1])
    m.button("Get started →", key="h2", type="primary", use_container_width=True, on_click=go, args=("login",))
    st.markdown('<div class="foot"><span>© 2026 LionDoc</span>'
                '<span>Answers come only from your documents.</span></div>', unsafe_allow_html=True)


st.markdown("""<style>
.st-key-topbar{border-bottom:1px solid #2c2423;margin-bottom:1rem;padding-bottom:.4rem}
.ptitle{font-family:Georgia,serif;font-size:1.7rem;font-weight:600}
[class*="st-key-row_"]{transition:all .18s}
[class*="st-key-row_"]:hover{border-color:#ef4444!important;box-shadow:0 8px 24px rgba(239,68,68,.12)}
.fname{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fmeta{color:#a09390;font-size:.85rem}
.badge{display:inline-block;background:#2a1717;border:1px solid #3d2323;border-radius:8px;padding:1px 9px;font-size:.78rem}
.emptybox{text-align:center;padding:3rem 1rem;border:1px dashed #3a2c2b;border-radius:22px;background:#171313}
.emptybox .big{font-size:3rem}
.lbl{color:#a09390;font-size:.8rem;text-transform:uppercase;letter-spacing:.05em;margin-top:.7rem}
</style>""", unsafe_allow_html=True)

EXT = {".pdf": ("📕", "PDF", "application/pdf"), ".txt": ("📄", "TXT", "text/plain"),
       ".md": ("📝", "MD", "text/markdown")}


def my_files():
    d = DOCS / ss.user["id"]
    out = []
    if d.exists():
        for p in d.iterdir():
            if p.is_file() and p.suffix.lower() in EXT:
                stt = p.stat()
                out.append({"path": p, "name": p.name, "ext": p.suffix.lower(),
                            "size": stt.st_size, "time": stt.st_mtime})
    return sorted(out, key=lambda x: x["time"], reverse=True)


def fmt_size(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024


def avatar_html(px):
    p = AVATARS / f"{ss.user['id']}.png"
    base = f"width:{px}px;height:{px}px;border-radius:50%;flex:none;"
    if p.exists():
        b = base64.b64encode(p.read_bytes()).decode()
        return f'<img src="data:image/png;base64,{b}" style="{base}object-fit:cover;display:block">'
    return (f'<div style="{base}background:linear-gradient(135deg,#d62828,#ef4444);display:grid;'
            f'place-items:center;font-weight:700;font-size:{px // 2}px;color:#fff">{ss.user["name"][:1].upper()}</div>')


def topbar():
    titles = {"chat": "Chat", "files": "File management", "profile": "My profile"}
    with st.container(key="topbar"):
        a, b = st.columns([5, 1.6], vertical_alignment="center")
        a.markdown(f'<div class="ptitle">{titles[ss.view]}</div>', unsafe_allow_html=True)
        b.button("👤 " + ss.user["name"].split()[0][:12], key="tb_prof", use_container_width=True,
                 help="Open your profile", on_click=lambda: ss.update(view="profile"))


@st.dialog("Preview", width="large")
def preview_dialog(f):
    st.markdown(f"**{f['name']}** · {fmt_size(f['size'])}")
    try:
        with st.spinner("Loading preview..."):
            if f["ext"] == ".pdf":
                pages = PdfReader(f["path"]).pages
                n = st.number_input(f"Page (1 to {len(pages)})", 1, len(pages), 1) if len(pages) > 1 else 1
                text = pages[int(n) - 1].extract_text() or ""
                text = text or "No selectable text on this page (it may be a scanned image)."
            else:
                text = f["path"].read_text(encoding="utf-8", errors="ignore")[:20000]
        with st.container(height=420):
            st.markdown(text) if f["ext"] == ".md" else st.text(text)
    except Exception as e:
        st.error(f"Could not preview this file: {e}")


@st.dialog("Delete document?")
def delete_dialog(f, rag):
    st.write(f"**{f['name']}** and its search data will be removed permanently. Your other documents are not affected.")
    a, b = st.columns(2)
    if a.button("Cancel", use_container_width=True):
        st.rerun()
    if b.button("Delete", type="primary", use_container_width=True):
        try:
            with st.spinner("Deleting..."):
                rag.delete_document(f["name"], ss.user["id"])
                f["path"].unlink(missing_ok=True)
                ss.docs = [d for d in ss.docs if d[0] != f["name"]]
            ss.files_flash = ("ok", f"Deleted {f['name']}.")
        except Exception as e:
            ss.files_flash = ("err", f"Could not delete {f['name']}: {e}")
        st.rerun()


def files_view(rag):
    flash = ss.pop("files_flash", None)
    if flash:
        (st.success if flash[0] == "ok" else st.error)(flash[1])
    try:
        with st.spinner("Loading your documents..."):
            files = my_files()
    except Exception as e:
        st.error(f"Could not load your documents: {e}")
        return
    st.metric("Total documents", len(files))
    if not files:
        st.markdown('<div class="emptybox"><div class="big">📂</div><h3>No documents yet</h3>'
                    '<p class="fmeta">Upload a PDF, TXT or Markdown file from the sidebar in Chat, '
                    'and it will appear here.</p></div>', unsafe_allow_html=True)
        st.button("Go to Chat", type="primary", on_click=lambda: ss.update(view="chat"))
        return
    c1, c2 = st.columns([3, 2])
    q = c1.text_input("Search", placeholder="🔍 Search documents by name", label_visibility="collapsed")
    kinds = c2.multiselect("Type", ["PDF", "TXT", "MD"], default=["PDF", "TXT", "MD"],
                           label_visibility="collapsed", placeholder="File type")
    shown = [f for f in files if q.lower() in f["name"].lower() and EXT[f["ext"]][1] in kinds]
    st.caption(f"Showing {len(shown)} of {len(files)} documents")
    if not shown:
        st.info("No documents match your search or filter.")
    for i, f in enumerate(shown):
        icon, kind, mime = EXT[f["ext"]]
        with st.container(border=True, key=f"row_{i}"):
            a, b, c, d = st.columns([3.4, 1.7, 1.9, 2.4], vertical_alignment="center")
            a.markdown(f'<div class="fname">{icon} {Path(f["name"]).stem}</div>'
                       f'<div class="fmeta">{f["ext"]} · <span class="badge">{kind}</span></div>', unsafe_allow_html=True)
            b.markdown(f'<div class="fmeta">Size</div>{fmt_size(f["size"])}', unsafe_allow_html=True)
            c.markdown(f'<div class="fmeta">Uploaded</div>{datetime.fromtimestamp(f["time"]):%d %b %Y, %H:%M}',
                       unsafe_allow_html=True)
            p, dl, de = d.columns(3)
            if p.button("👁", key=f"pv{i}", help="Preview", use_container_width=True):
                preview_dialog(f)
            try:
                dl.download_button("⬇", f["path"].read_bytes(), f["name"], mime, key=f"dl{i}",
                                   help="Download", use_container_width=True)
            except Exception:
                dl.button("⬇", key=f"dl{i}", disabled=True, help="File not available")
            if de.button("🗑", key=f"de{i}", help="Delete", use_container_width=True):
                delete_dialog(f, rag)


def profile_view():
    u = ss.user
    au, meta = None, {}
    try:
        au = ss.sb.auth.get_user().user
        meta = au.user_metadata or {}
    except Exception:
        st.warning("Could not refresh your account details just now. Showing what was loaded at login.")
    if ss.get("prof_flash"):
        kind, msg = ss.pop("prof_flash")
        (st.success if kind == "ok" else st.error)(msg)
    name = meta.get("full_name") or u["name"]
    docs = len(my_files())
    fmt = lambda v: str(v)[:10] if v else "Not available"
    with st.container(border=True):
        a, b = st.columns([1, 4], vertical_alignment="center")
        a.markdown(avatar_html(96), unsafe_allow_html=True)
        b.markdown(f"### {name}\n{u['email']}")
        c1, c2 = st.columns(2)
        c1.markdown('<div class="lbl">Full name</div>' + name, unsafe_allow_html=True)
        c2.markdown('<div class="lbl">Email</div>' + u["email"], unsafe_allow_html=True)
        c1.markdown('<div class="lbl">Username</div>' + (meta.get("username") or meta.get("user_name") or "Not set"),
                    unsafe_allow_html=True)
        c2.markdown('<div class="lbl">Member since</div>' + fmt(getattr(au, "created_at", None)), unsafe_allow_html=True)
        c1.markdown('<div class="lbl">Total documents</div>' + str(docs), unsafe_allow_html=True)
        c2.markdown('<div class="lbl">Last sign in</div>' + fmt(getattr(au, "last_sign_in_at", None)), unsafe_allow_html=True)
        c1.markdown('<div class="lbl">Sign-in method</div>Email and password', unsafe_allow_html=True)
        c2.markdown('<div class="lbl">Email status</div>' +
                    ("Confirmed" if getattr(au, "email_confirmed_at", None) else "Not confirmed"), unsafe_allow_html=True)
    if not ss.get("editing"):
        e1, e2, _ = st.columns([1.2, 1, 2])
        e1.button("✏️ Edit profile", type="primary", use_container_width=True, on_click=lambda: ss.update(editing=True))
        if e2.button("Log out", use_container_width=True):
            try:
                ss.sb.auth.sign_out()
            except Exception:
                pass
            ss.user, ss.chats, ss.active, ss.docs, ss.page, ss.view = None, {}, None, [], "home", "chat"
            st.rerun()
        return
    with st.form("edit_profile"):
        new_name = st.text_input("Full name", value=name)
        pic = st.file_uploader("Profile picture (PNG or JPG)", type=["png", "jpg", "jpeg"])
        s1, s2 = st.columns(2)
        save_btn = s1.form_submit_button("Save changes", type="primary", use_container_width=True)
        cancel = s2.form_submit_button("Cancel", use_container_width=True)
    if cancel:
        ss.editing = False
        st.rerun()
    if save_btn:
        if not new_name.strip():
            st.error("Full name cannot be empty.")
            return
        try:
            with st.spinner("Saving..."):
                ss.sb.auth.update_user({"data": {"full_name": new_name.strip()}})
                if pic is not None:
                    img = ImageOps.fit(Image.open(pic).convert("RGB"), (256, 256))
                    img.save(AVATARS / f"{u['id']}.png")
            ss.user["name"] = new_name.strip()
            ss.prof_flash = ("ok", "Profile updated.")
            ss.editing = False
        except Exception as e:
            st.error(f"Could not save your changes: {e}")
            return
        st.rerun()


if ss.user:
    chat_view()
else:
    navbar()
    login_view() if ss.page == "login" else landing_view()