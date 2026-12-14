import base64
import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from openai import OpenAI
from gtts import gTTS

st.set_page_config(page_title="BEBO • Desi AI", page_icon="💃")

CARTOON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 240">
<circle cx="100" cy="115" r="96" fill="#ffffff" opacity=".12"/>
<path d="M100 18C42 18 38 80 36 130L20 228H180L164 130C162 80 158 18 100 18Z" fill="#ffb703"/>
<ellipse cx="100" cy="82" rx="53" ry="56" fill="#2b1420"/>
<rect x="88" y="120" width="24" height="34" rx="10" fill="#e8a57c"/>
<path d="M42 240Q46 158 88 146Q100 162 112 146Q154 158 158 240Z" fill="#e6007e"/>
<path d="M88 146Q100 172 112 146" fill="none" stroke="#ffd60a" stroke-width="5"/>
<circle cx="100" cy="182" r="4" fill="#ffd60a"/><circle cx="100" cy="200" r="4" fill="#ffd60a"/>
<ellipse cx="100" cy="92" rx="43" ry="47" fill="#f2b48c"/>
<path d="M56 90Q52 36 100 36Q148 36 144 90Q122 76 100 50Q78 76 56 90Z" fill="#2b1420"/>
<path d="M100 38V62" stroke="#ffd60a" stroke-width="3"/>
<circle cx="100" cy="66" r="6" fill="#ffd60a"/><circle cx="100" cy="66" r="2.5" fill="#e5383b"/>
<path d="M70 82q11-7 22 0M108 82q11-7 22 0" fill="none" stroke="#2b1420" stroke-width="3"/>
<ellipse cx="81" cy="94" rx="6" ry="8" fill="#2b1420"/>
<path d="M110 95q9-9 19 0" fill="none" stroke="#2b1420" stroke-width="4" stroke-linecap="round"/>
<circle cx="83" cy="91" r="2.2" fill="#fff"/>
<circle cx="70" cy="109" r="8" fill="#ff6b8a" opacity=".55"/>
<circle cx="130" cy="109" r="8" fill="#ff6b8a" opacity=".55"/>
<path d="M82 113Q100 138 118 113Z" fill="#c9184a"/><path d="M87 115H113L109 120H91Z" fill="#fff"/>
<g fill="#ffd60a"><circle cx="57" cy="106" r="4"/><path d="M48 124Q57 104 66 124Z"/>
<circle cx="143" cy="106" r="4"/><path d="M134 124Q143 104 152 124Z"/></g>
<g fill="#2b1420"><ellipse cx="60" cy="140" rx="11" ry="14"/><ellipse cx="55" cy="164" rx="10" ry="13"/>
<ellipse cx="59" cy="187" rx="9" ry="12"/></g>
<path d="M59 197L46 226M59 197V230M59 197L72 226" stroke="#ff006e" stroke-width="6"/>
<path d="M136 152Q170 170 172 240H134Q150 195 136 152Z" fill="#ffb703"/>
<path d="M143 162Q163 188 161 236" fill="none" stroke="#06d6a0" stroke-width="5" stroke-dasharray="6 7"/>
</svg>"""

GIRL = "data:image/svg+xml;base64," + base64.b64encode(CARTOON.encode()).decode()

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&family=Baloo+2:wght@500;700&family=Baloo+Paaji+2:wght@500;700&display=swap');
.stApp, .stApp p, .stApp button, .stApp textarea
  {font-family:'Outfit','Baloo 2','Baloo Paaji 2',sans-serif;}
[data-testid="stAppViewContainer"] {background:
  radial-gradient(circle at 12% 10%, #7c3aed66, transparent 40%),
  radial-gradient(circle at 90% 20%, #2563eb59, transparent 40%),
  radial-gradient(circle at 75% 90%, #d946ef4d, transparent 40%), #0b0620;}
[data-testid="stHeader"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {background:transparent;}
[data-testid="stMainBlockContainer"] {max-width:820px; padding-top:3.5rem;}
[data-testid="stSidebar"] {background:#140c2ee6; border-right:1px solid #ffffff1f;}
.hero {text-align:center; margin-bottom:22px;}
.girl {width:min(230px,60vw); animation:float 4s ease-in-out infinite;
  filter:drop-shadow(0 0 26px #d946efaa);}
.title {font-size:clamp(2.6rem,9vw,4.2rem); font-weight:800; letter-spacing:6px;
  background:linear-gradient(90deg,#60a5fa,#c084fc,#f472b6);
  -webkit-background-clip:text; color:transparent;}
.bubble {display:inline-block; padding:8px 20px; border-radius:24px;
  background:#ffffff14; border:1px solid #f472b6;}
.stButton button {border-radius:18px; background:#ffffff0f;
  border:1px solid #ffffff2e; transition:.25s;}
.stButton button:hover {transform:translateY(-3px); border-color:#e879f9;
  box-shadow:0 8px 28px #a855f766; color:white;}
[class*="st-key-card"] button {min-height:84px;}
[data-testid="stChatMessage"] {padding:14px 18px; margin-bottom:10px;
  border-radius:6px 22px 22px 22px; background:#ffffff12; border:1px solid #ffffff1f;}
[class*="st-key-user"] [data-testid="stChatMessage"] {flex-direction:row-reverse;
  margin-left:auto; width:fit-content; max-width:85%; border-radius:22px 6px 22px 22px;
  background:linear-gradient(135deg,#4f46e5,#9333ea,#c026d3);}
[data-testid="stChatInput"] > div {border-radius:32px; background:#1b1238e6;
  border:1.5px solid #a855f7; box-shadow:0 0 24px #7c3aed55;}
@keyframes float {50% {transform:translateY(-10px);}}
</style>""", unsafe_allow_html=True)

client = OpenAI(api_key=st.secrets["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1")

SYSTEM = """You are Bebo, a witty, savage and intelligent multilingual chatbot with a bold
Punjabi personality. You talk like the user's funniest Punjabi friend: desi humour and
playful roasting. Always give the accurate, practical answer, not only jokes.
Roast only lightly. Never insult religion, caste, gender, body, looks or disability, and
never use abusive words. For sad or serious topics, drop the jokes and be kind and clear.
If asked to stop roasting, stop.
For weather, news, prices, scores or anything recent, always use browser search,
and say what date or time the information is from. Never make up facts. Keep answers short."""

ALL_THREE = ("Give the full answer three times in separate paragraphs: English, "
             "then Hindi (Devanagari), then Punjabi (Gurmukhi).")
LANGUAGES = {
    "✨ Auto": "Use the language the user asks for. If they ask for all three: " + ALL_THREE
               + " Otherwise match their latest message: English, Devanagari for Hindi or "
                 "Hinglish, Gurmukhi for Punjabi.",
    "English": "Reply in English.",
    "हिन्दी": "Reply in Hindi, in Devanagari.",
    "ਪੰਜਾਬੀ": "Reply in Punjabi, in Gurmukhi.",
    "🌍 All three": ALL_THREE,
}


def voice_language(text):
    if any("\u0a00" <= ch <= "\u0a7f" for ch in text):
        return "pa"
    if any("\u0900" <= ch <= "\u097f" and ch not in "।॥" for ch in text):
        return "hi"
    return "en"


def make_audio(reply):
    clean = re.sub(r"https?://\S+|[*#|]", "", reply)[:2500]
    audio = io.BytesIO()
    for line in clean.split("\n"):
        if any(ch.isalnum() for ch in line):
            gTTS(line, lang=voice_language(line)).write_to_fp(audio)
    return audio.getvalue()


st.session_state.setdefault("chat", [])
st.session_state.setdefault("past", [])


def new_chat():
    if st.session_state.chat:
        st.session_state.past.insert(0, st.session_state.chat)
    st.session_state.chat = []


def clear_chat():
    st.session_state.chat = []


def open_chat(index):
    chosen = st.session_state.past.pop(index)
    new_chat()
    st.session_state.chat = chosen


with st.sidebar:
    st.markdown(f'<div class="hero"><img src="{GIRL}" width="120"><h3>BEBO</h3></div>',
                unsafe_allow_html=True)
    st.button("➕ New Chat", on_click=new_chat, use_container_width=True)
    st.button("🗑️ Clear Chat", on_click=clear_chat, use_container_width=True)
    language = st.selectbox("🌐 Reply language", list(LANGUAGES))
    for n, old in enumerate(st.session_state.past[:5]):
        st.button("💬 " + old[0]["content"][:28], key=f"past{n}",
                  on_click=open_chat, args=(n,), use_container_width=True)

prompt = st.chat_input("Bol bhi do… ask BEBO anything ✨", accept_audio=True)

picked = None
welcome = st.empty()
if not st.session_state.chat and not prompt:
    with welcome.container():
        st.markdown(f"""<div class="hero"><img class="girl" src="{GIRL}" alt="Bebo">
<div class="title">BEBO</div>
<div class="bubble">Sat Sri Akal ji! 🙏 Desi dil, savage wit, smart jawab.</div></div>""",
                    unsafe_allow_html=True)
        questions = ["🌤️ What is the weather in Ludhiana?",
                     "📰 पंजाब की आज की 3 बड़ी खबरें बताओ",
                     "😂 ਮੈਨੂੰ ਪਿਆਰ ਨਾਲ ਰੋਸਟ ਕਰੋ",
                     "📚 Make me a fun study plan"]
        columns = st.columns(2)
        for i, q in enumerate(questions):
            if columns[i % 2].button(q, key=f"card{i}", use_container_width=True):
                picked = q

avatars = {"user": "🧑", "assistant": "💃"}
for i, m in enumerate(st.session_state.chat):
    with st.container(key=f"{m['role']}{i}"):
        with st.chat_message(m["role"], avatar=avatars[m["role"]]):
            st.write(m["content"])
            if m["role"] == "assistant" and st.button("🔊 Listen", key=f"listen{i}"):
                try:
                    st.audio(make_audio(m["content"]), format="audio/mp3", autoplay=True)
                except Exception as e:
                    st.error(f"Voice didn't work: {e}")

if prompt or picked:
    welcome.empty()
    answered = False
    try:
        text = picked or prompt.text
        if prompt and prompt.audio:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("speech.wav", prompt.audio.getvalue())).text
        if text:
            with st.container(key="user_new"):
                st.chat_message("user", avatar="🧑").write(text)
            st.session_state.chat.append({"role": "user", "content": text})
            today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y, %I:%M %p IST")
            with st.spinner("💃 Bebo is cooking a reply..."):
                r = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "system",
                               "content": f"{SYSTEM}\n{LANGUAGES[language]}\nNow: {today}"}]
                             + st.session_state.chat[-4:],
                    tools=[{"type": "browser_search"}],
                    tool_choice="auto",
                    reasoning_effort="low")
            reply = re.sub(r"【.*?】", "", r.choices[0].message.content or "")
            st.session_state.chat.append({"role": "assistant", "content": reply})
            answered = True
    except Exception as e:
        st.error(f"Oho! Something went wrong: {e}")

    if answered:
        st.rerun()
