"""Shared session timer for track marshals (upstairs) and reception (downstairs).

State lives on the Streamlit server (one shared object), so every device that opens
the app sees the same timer. Use ?display=1 on the URL for a controls-free screen.
"""
import threading
import time

import streamlit as st
import streamlit.components.v1 as components

DEFAULT_MIN = 20
RED_LIGHT_AT = 15 * 60  # marshal reminder when 15:00 is left
PIZZA_AT = 7 * 60       # reception reminder when 7:00 is left
PIZZA_SHOW_FOR = 60     # ...and it disappears at the 6:00 mark

st.set_page_config(page_title="Whizz Kart Timer", page_icon="⏱️", layout="wide")


@st.cache_resource
def shared():
    """One dict + lock shared by every browser session on this server."""
    return {
        "lock": threading.Lock(),
        "status": "idle",  # idle | running | paused
        "duration": DEFAULT_MIN * 60.0,
        "remaining": DEFAULT_MIN * 60.0,
        "ends_at": 0.0,
        "rl_armed": False,  # red light reminder due this session
        "rl_done": False,
        "pz_armed": False,  # pizza reminder due this session
    }


S = shared()


def remaining() -> float:
    if S["status"] == "running":
        return max(0.0, S["ends_at"] - time.time())
    return S["remaining"]


# ---- actions -------------------------------------------------------------
def start():
    with S["lock"]:
        if S["status"] == "running":
            return
        rem = S["remaining"] if S["remaining"] > 0 else S["duration"]
        if S["status"] == "idle":  # fresh start (not a resume): arm the reminders
            S.update(rl_armed=rem > RED_LIGHT_AT, rl_done=False, pz_armed=rem > PIZZA_AT)
        S.update(status="running", remaining=rem, ends_at=time.time() + rem)


def pause():
    with S["lock"]:
        if S["status"] == "running":
            S.update(status="paused", remaining=remaining(), ends_at=0.0)


def set_length(minutes: float):
    minutes = max(1, min(180, int(minutes)))
    with S["lock"]:
        S.update(status="idle", duration=minutes * 60.0, remaining=minutes * 60.0, ends_at=0.0,
                 rl_armed=False, rl_done=False, pz_armed=False)


def confirm_red_light():
    S["rl_done"] = True


def adjust(minutes: int):
    d = minutes * 60.0
    with S["lock"]:
        if S["status"] == "running":
            S["ends_at"] = max(time.time(), S["ends_at"] + d)
        else:
            S["remaining"] = max(0.0, S["remaining"] + d)
        S["duration"] = max(60.0, S["duration"] + d)


# ---- styling (navy / yellow / red racing look) -----------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Rubik:ital,wght@1,800&family=Rubik:wght@500;700&display=swap');
.stApp{background:#1f3489;color:#fff;font-family:'Rubik',sans-serif}
header[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:1.5rem;max-width:1200px}
h1.race,.race{font-family:'Rubik',sans-serif;font-style:italic;font-weight:800;text-transform:uppercase}
.card{background:#fdc72e;color:#101735;border-radius:8px;padding:clamp(14px,3vw,36px);text-align:center;
      box-shadow:0 8px 0 rgba(0,0,0,.25);overflow:hidden;container-type:inline-size}
.state{display:inline-block;background:#101735;color:#fdc72e;padding:6px 22px;transform:skewX(-10deg);
       letter-spacing:.12em;font-size:clamp(16px,2.4vw,26px)}
.clock{font-size:min(21cqw,320px);line-height:1.1;white-space:nowrap;color:#fff;-webkit-text-stroke:.018em #101735;letter-spacing:.03em;
       paint-order:stroke fill;font-variant-numeric:tabular-nums;padding:.05em .1em .1em 0;
       filter:drop-shadow(.03em .03em 0 #e8202a) drop-shadow(.03em .03em 0 #101735)}
.clock.paused{color:#ffe9a0}
.card.low{animation:redflash 1s step-end infinite}
.card.done{animation:redflash .6s step-end infinite}
@keyframes redflash{0%{background:#fdc72e}50%{background:#e8202a}}
@media (prefers-reduced-motion:reduce){.card.low,.card.done{animation:none;background:#e8202a}}
.bar{height:16px;border-radius:4px;background:rgba(16,23,53,.18);overflow:hidden;max-width:900px;margin:6px auto 0}
.bar>div{height:100%;background:#1f3489;border-radius:4px}
div.stButton>button{font-weight:700;border-radius:12px;border:2px solid rgba(255,255,255,.35);
                    background:#16256a;color:#fff}
div.stButton>button:hover{border-color:#fff;color:#fff}
div.stButton>button[kind="primary"]{background:#e8202a;border-color:#fff;color:#fff}
.alert{background:#101735;color:#fdc72e;border:4px solid #fff;border-radius:10px;text-align:center;
       padding:clamp(14px,2.5vw,28px);margin-bottom:14px;font-size:clamp(26px,5vw,64px);line-height:1.15;
       animation:pulse 1.2s ease-in-out infinite}
@keyframes pulse{50%{background:#e8202a;color:#fff}}
@media (prefers-reduced-motion:reduce){.alert{animation:none}}
.tag{color:#fdc72e;font-weight:700;letter-spacing:.06em;text-transform:uppercase;font-size:13px}
</style>
""",
    unsafe_allow_html=True,
)


TAB_ALERT_JS = """
<script>
(function(){
  var P = window.parent, W = P.__wk = P.__wk || {};
  W.status = "__STATUS__"; W.rem = __REM__; W.t0 = Date.now();
  if (W.on) return;
  W.on = true;
  // The ticking logic is injected into the parent page itself so it keeps
  // running even if this small helper frame is re-created.
  var code = "(" + function(){
    var W = window.__wk, d = document, BASE = "Whizz Kart Timer";
    var l0 = d.querySelector("link[rel~='icon']"); W.orig = l0 ? l0.href : "";
    function fav(red){
      var l = d.querySelector("link[rel~='icon']");
      if (!l){ l = d.createElement("link"); l.rel = "icon"; d.head.appendChild(l); }
      l.href = red ? "data:image/svg+xml," + encodeURIComponent(
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><circle cx='16' cy='16' r='15' fill='#e8202a'/></svg>") : W.orig;
    }
    function tick(){
      var r = W.status === "running" ? Math.max(0, W.rem - (Date.now() - W.t0) / 1000) : W.rem;
      var s = Math.ceil(r), m = Math.floor(s / 60), ss = ("0" + (s % 60)).slice(-2);
      var on = Math.floor(Date.now() / 500) % 2 === 0;
      if (W.status === "running" && r <= 0){
        d.title = on ? "TIME'S UP!" : "STOP SESSION"; fav(on);
      } else if (W.status === "running" && r <= 120){
        d.title = on ? "\\u26A0 " + m + ":" + ss + " LEFT" : BASE; fav(on);
      } else {
        d.title = W.status === "running" ? m + ":" + ss + " | " + BASE : BASE; fav(false);
      }
    }
    setInterval(tick, 500);
    try {  // a worker timer is not slowed down in background tabs
      var w = new Worker(URL.createObjectURL(new Blob(
        ["setInterval(function(){postMessage(1)},500)"], {type: "text/javascript"})));
      w.onmessage = tick;
    } catch (e) {}
  }.toString() + ")();";
  var el = P.document.createElement("script");
  el.textContent = code;
  P.document.head.appendChild(el);
})();
</script>
"""

display_only = st.query_params.get("display") == "1"

top = st.columns([4, 1])
top[0].markdown('<h1 class="race">Whizz Kart Timer</h1>', unsafe_allow_html=True)
if not display_only:
    display_only = top[1].toggle("Reception only", value=False)


@st.fragment(run_every=1)
def timer_view():
    r = remaining()
    running = S["status"] == "running"
    done = running and r <= 0
    state = "Time's up" if done else "Running" if running else "Paused" if S["status"] == "paused" else "Ready"
    cls = "done" if done else "low" if running and r <= 60 else "paused" if S["status"] == "paused" else ""
    secs = int(-(-r // 1))  # ceil
    pct = max(0, min(100, r / S["duration"] * 100)) if S["duration"] else 0
    if display_only:
        if S["pz_armed"] and running and PIZZA_AT - PIZZA_SHOW_FOR < r <= PIZZA_AT:
            st.markdown('<div class="alert race">🍕 Pizza\'s in oven?</div>', unsafe_allow_html=True)
    elif S["rl_armed"] and not S["rl_done"] and S["status"] != "idle" and 0 < r <= RED_LIGHT_AT:
        st.markdown('<div class="alert race">🚦 Have you done a red light test?</div>', unsafe_allow_html=True)
        st.button("Yes, done", key="rl_yes", type="primary", use_container_width=True, on_click=confirm_red_light)
    st.markdown(
        f"""<div class="card {cls}">
        <div class="state race">{state}</div>
        <div class="clock race {cls}">{secs // 60:02d}:{secs % 60:02d}</div>
        <div class="bar"><div style="width:{pct:.1f}%"></div></div></div>""",
        unsafe_allow_html=True,
    )
    components.html(
        TAB_ALERT_JS.replace("__STATUS__", S["status"]).replace("__REM__", f"{r:.2f}"), height=0)
    if display_only:
        return

    st.write("")
    c = st.columns(3)
    c[0].button("Resume" if S["status"] == "paused" else "Start", type="primary",
                use_container_width=True, disabled=running, on_click=start)
    c[1].button("Pause", use_container_width=True, disabled=not running or done, on_click=pause)
    c[2].button(f"Reset to {DEFAULT_MIN}", use_container_width=True, on_click=set_length, args=(DEFAULT_MIN,))

    st.markdown('<span class="tag">Forgot to start? Adjust time</span>', unsafe_allow_html=True)
    a = st.columns(4)
    for col, m in zip(a, (-5, -1, 1, 5)):
        col.button(f"{m:+d} min", key=f"adj{m}", use_container_width=True, on_click=adjust, args=(m,))

    e = st.columns([2, 1])
    minutes = e[0].number_input("Set exact length (minutes)", 1, 180, DEFAULT_MIN, key="exact")
    e[1].write("")
    e[1].write("")
    e[1].button("Set", use_container_width=True, on_click=lambda: set_length(st.session_state["exact"]))


timer_view()
