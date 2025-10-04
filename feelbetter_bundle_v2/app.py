import json
import os
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="FeelBetter", page_icon="💜", layout="centered")

def load_data():
    here = Path(__file__).resolve().parent
    env_path = os.environ.get("CONTENT_JSON", "").strip()
    candidates = [Path(env_path)] if env_path else []
    candidates += [here / "content.json", Path.cwd() / "content.json", Path("/mount/src/wtfnew/content.json"), Path("/app/content.json"), Path("/mnt/data/content.json")]
    for p in candidates:
        if p and p.is_file():
            with p.open("r", encoding="utf-8") as f:
                return json.load(f)
    st.error("content.json not found; set CONTENT_JSON or place it next to the app file."); st.stop()

@st.cache_data
def get_data():
    return load_data()

def to_title(s):
    return s.replace("_", " ").strip().title()

def extract_feelings(data):
    s = set()
    if isinstance(data, dict):
        base = data.get("feelings") or []
        for x in base:
            if isinstance(x, str):
                s.add(x.strip())
        for v in data.values():
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict):
                        for k2 in ("feelings","buzzwords","tags"):
                            vv = item.get(k2, [])
                            for x in vv if isinstance(vv, list) else []:
                                if isinstance(x, str):
                                    s.add(x.strip())
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                for k in ("feelings","buzzwords","tags"):
                    v = item.get(k, [])
                    for x in v if isinstance(v, list) else []:
                        if isinstance(x, str):
                            s.add(x.strip())
    base = {"Anxious","Stressed","Worried","Sad","Lonely","Angry","Overwhelmed","Tired","Numb","Guilty","Embarrassed","Jealous","Frustrated","Bored","Confused","Excited","Hopeful","Calm","Curious","Motivated"}
    s |= base
    out = sorted({to_title(x) for x in s if x and isinstance(x, str)})
    return out

def extract_events():
    return ["Family","Friends","School","Sports","Online","Body Image","Bullying","Relationship","Grade","Conflict","Change","Loss","Money","Identity","Health","Rumor","Social Media"]

def init_state():
    defaults = {"page":"feelings","selected_feelings": set(),"selected_events": set()}
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def chip(text, group, selected_color="rgba(0,0,0,0.08)"):
    key = f"chip_{group}_{text}"
    selected = text in st.session_state[group]
    css = f"""
    <style>
    div[data-testid="{key}"] button {{
        border: 1px solid rgba(0,0,0,0.1);
        border-radius: 9999px;
        padding: 0.6rem 1rem;
        font-size: 1rem;
        line-height: 1.2;
        transition: transform .02s ease-in-out, background-color .2s ease;
        background-color: {'%s' % selected_color if selected else 'white'};
    }}
    div[data-testid="{key}"] button:active {{ transform: scale(0.98); }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
    clicked = st.button(text, key=key)
    st.markdown(f'<div style="display:none" data-testid="{key}"></div>', unsafe_allow_html=True)
    if clicked:
        s = st.session_state[group]
        if text in s:
            s.remove(text)
        else:
            s.add(text)

def chip_grid(options, group, per_row=3):
    row = []
    for i, item in enumerate(options, 1):
        row.append(item)
        if i % per_row == 0:
            cols = st.columns(len(row), gap="small")
            for j, text in enumerate(row):
                with cols[j]:
                    chip(text, group)
            row = []
    if row:
        cols = st.columns(len(row), gap="small")
        for j, text in enumerate(row):
            with cols[j]:
                chip(text, group)

def header(title, subtitle):
    st.markdown(f"""
        <div style="text-align:center;margin-top:0.5rem;margin-bottom:1rem;">
            <div style="font-size:2.2rem;font-weight:800;letter-spacing:.2px">{title}</div>
            <div style="opacity:.8;margin-top:.25rem">{subtitle}</div>
        </div>
    """, unsafe_allow_html=True)

def nav_tabs():
    left, mid, right = st.columns(3)
    with left:
        if st.button("How do you feel?", type="secondary"):
            st.session_state.page = "feelings"
    with mid:
        if st.button("Did something happen?", type="secondary"):
            st.session_state.page = "events"
    with right:
        if st.button("Explore practices", type="secondary"):
            st.session_state.page = "explore"

def gather_items(data):
    items = []
    def add_item(d):
        if isinstance(d, dict):
            items.append(d)
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                for item in v:
                    add_item(item)
    if isinstance(data, list):
        for item in data:
            add_item(item)
    return items

def filter_practices(data, feelings, events):
    items = gather_items(data)
    fset = {x.lower() for x in feelings}
    eset = {x.lower() for x in events}
    out = []
    for it in items:
        tags = {x.lower() for x in (it.get("tags") or []) if isinstance(x, str)}
        feels = {x.lower() for x in (it.get("feelings") or []) if isinstance(x, str)}
        cause = {x.lower() for x in (it.get("events") or []) if isinstance(x, str)}
        score = 0
        if fset:
            score += len(fset & (feels | tags))
        if eset:
            score += len(eset & (cause | tags))
        if not fset and not eset:
            score = 1
        if score > 0:
            out.append((score, it))
    out.sort(key=lambda x: (-x[0], str(x[1].get("title", ""))))
    return [it for _, it in out][:24]

def practice_card(it):
    title = it.get("title") or "Practice"
    minutes = it.get("minutes")
    modality = it.get("modality")
    desc = it.get("desc") or it.get("description") or ""
    tags = [to_title(x) for x in (it.get("tags") or []) if isinstance(x, str)]
    st.markdown(f"""
        <div class="card">
            <div class="card-title">{title}</div>
            <div class="card-meta">{(str(minutes)+' min') if minutes else ''}{(' • '+to_title(modality)) if modality else ''}</div>
            <div class="card-desc">{desc}</div>
            <div class="card-tags">{' '.join([f'<span class="tag">{t}</span>' for t in tags])}</div>
        </div>
    """, unsafe_allow_html=True)

def cards_grid(items):
    for i in range(0, len(items), 2):
        row_items = items[i:i+2]
        cols = st.columns(len(row_items), gap="large")
        for j, it in enumerate(row_items):
            with cols[j]:
                practice_card(it)

def base_css():
    st.markdown("""
        <style>
        html, body, [data-testid="stAppViewContainer"] { background: #ECE6F8; }
        .block-container { padding-top: 2rem; padding-bottom: 4rem; }
        .card { background: white; border: 1px solid rgba(0,0,0,0.06); border-radius: 20px; padding: 1rem 1rem 0.75rem 1rem; box-shadow: 0 10px 20px rgba(0,0,0,0.04); }
        .card + .card { margin-top: 1rem; }
        .card-title { font-size: 1.1rem; font-weight: 700; margin-bottom: .25rem; }
        .card-meta { font-size: .9rem; opacity: .7; margin-bottom: .5rem; }
        .card-desc { font-size: .95rem; line-height: 1.4; margin-bottom: .6rem; }
        .tag { display:inline-block; padding:.2rem .5rem; border-radius:9999px; background: rgba(0,0,0,0.06); margin-right:.3rem; margin-bottom:.3rem; font-size:.8rem; }
        button[kind="secondary"] { background: white; border: 1px solid rgba(0,0,0,0.1); border-radius: 9999px; }
        </style>
    """, unsafe_allow_html=True)

def feelings_page(feelings):
    header("How do you feel?", "Tap a few that fit")
    chip_grid(feelings, "selected_feelings", per_row=3)

def events_page(events):
    header("Did something happen?", "Pick anything that fits")
    chip_grid(events, "selected_events", per_row=3)

def explore_page(data):
    header("Explore practices", "Based on what you chose")
    items = filter_practices(data, list(st.session_state["selected_feelings"]), list(st.session_state["selected_events"]))
    if not items:
        st.info("Once you pick some feelings or events, ideas will show here.")
    else:
        cards_grid(items)

def main():
    base_css()
    init_state()
    data = get_data()
    feelings = extract_feelings(data)
    events = extract_events()
    nav_tabs()
    page = st.session_state.page
    if page == "feelings":
        feelings_page(feelings)
    elif page == "events":
        events_page(events)
    else:
        explore_page(data)

if __name__ == "__main__":
    main()
