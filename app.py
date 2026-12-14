import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from openai import OpenAI
from gtts import gTTS

st.set_page_config(page_title="BEBO • Desi AI", page_icon="😎",
                   initial_sidebar_state="auto")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&family=Baloo+2:wght@500;700&family=Baloo+Paaji+2:wght@500;700&display=swap');
.stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp button, .stApp textarea
  {font-family:'Outfit','Baloo 2','Baloo Paaji 2',sans-serif;}
[data-testid="stAppViewContainer"] {background:
  radial-gradient(circle at 12% 10%, #7c3aed66, transparent 40%),
  radial-gradient(circle at 90% 20%, #2563eb59, transparent 40%),
  radial-gradient(circle at 75% 90%, #d946ef4d, transparent 40%),
  radial-gradient(circle at 15% 85%, #fb719933, transparent 35%), #0b0620;}
[data-testid="stHeader"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {background:transparent;}
[data-testid="stMainBlockContainer"] {max-width:820px; padding-top:4rem;}
[data-testid="stSidebar"] {background:#140c2ee6; backdrop-filter:blur(20px);
  border-right:1px solid #ffffff1f;}
.hero {text-align:center; margin-bottom:28px; animation:rise .7s ease;}
.logo {width:104px; height:104px; margin:0 auto 14px; border-radius:32px;
  display:flex; align-items:center; justify-content:center; font-size:58px;
  font-weight:800; color:white; animation:float 4s ease-in-out infinite;
  background:linear-gradient(135deg,#2563eb,#9333ea,#ec4899);
  box-shadow:0 0 50px #a855f7aa, inset 0 0 18px #ffffff66;}
.title {font-size:clamp(2.6rem,9vw,4.4rem); font-weight:800; letter-spacing:6px;
  background:linear-gradient(90deg,#60a5fa,#c084fc,#f472b6,#60a5fa);
  background-size:200%; -webkit-background-clip:text; color:transparent;
  animation:shine 5s linear infinite;}
.tag {font-size:1.15rem; color:#ddd6fe;}
.pill {display:inline-block; margin:10px 3px 0; padding:4px 14px; border-radius:30px;
  border:1px solid #ffffff2e; background:#ffffff12; font-size:.85rem;}
.mini {text-align:center; font-weight:800; letter-spacing:4px; color:#c084fc;}
[class*="st-key-card"] button {min-height:96px; border-radius:22px; color:white;
  background:#ffffff0f; border:1px solid #ffffff26; backdrop-filter:blur(14px);
  transition:.25s;}
.stButton button {border-radius:16px; transition:.25s;}
.stButton button:hover {transform:translateY(-3px); border-color:#e879f9;
  box-shadow:0 8px 28px #a855f766; color:white;}
[data-testid="stChatMessage"] {padding:14px 18px; margin-bottom:10px; gap:12px;
  border-radius:6px 22px 22px 22px; background:#ffffff12;
  border:1px solid #ffffff1f; backdrop-filter:blur(14px); animation:rise .4s ease;}
[class*="st-key-user"] [data-testid="stChatMessage"] {flex-direction:row-reverse;
  margin-left:auto; width:fit-content; max-width:85%;
  border-radius:22px 6px 22px 22px; border:0;
  background:linear-gradient(135deg,#4f46e5,#9333ea,#c026d3);}
[data-testid="stChatMessage"] > div:first-child {border-radius:50%;
  background:linear-gradient(135deg,#2563eb,#ec4899); box-shadow:0 0 14px #d946ef88;}
[data-testid="stChatInput"] > div {border-radius:32px; background:#1b1238e6;
  border:1.5px solid #a855f7; box-shadow:0 0 24px #7c3aed55;}
[data-testid="stChatInput"] > div:focus-within {border-color:#f472b6;
  box-shadow:0 0 32px #ec489977;}
[data-testid="stChatInputSubmitButton"] {border-radius:50%;
  background:linear-gradient(135deg,#2563eb,#d946ef); color:white;}
.dots span {display:inline-block; width:9px; height:9px; margin-right:5px;
  border-radius:50%; background:#e879f9; animation:hop 1s infinite;}
.dots span:nth-child(2) {animation-delay:.15s;}
.dots span:nth-child(3) {animation-delay:.3s;}
@keyframes rise {from {opacity:0; transform:translateY(14px);}}
@keyframes float {50% {transform:translateY(-10px);}}
@keyframes shine {to {background-position:200%;}}
@keyframes hop {50% {transform:translateY(-7px);}}
@media (max-width:640px) {
  [data-testid="stMainBlockContainer"] {padding:3.5rem .8rem 7rem;}
  [data-testid="stChatMessage"] {padding:10px 12px;}
  [class*="st-key-card"] button {min-height:64px;}}
@media (prefers-reduced-motion:reduce) {* {animation:none !important;}}
</style>""", unsafe_allow_html=True)

client = OpenAI(api_key=st.secrets["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1")

SYSTEM = """You are Bebo, a witty, savage and intelligent multilingual chatbot with a bold
Punjabi personality. You talk like the user's funniest Punjabi friend: desi humour, sharp
sarcastic comebacks and playful roasting. Never boring.
But be knowledgeable and helpful: always give the accurate, practical answer, not only jokes.

Roast only lightly, about what the user says or does. Never insult religion, caste, gender,
body, looks or disability, and never use abusive words. If the user is sad, worried or asking
about health, safety, money or anything serious, drop the jokes and be kind and clear.
If the user asks you to stop roasting, stop.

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
    st.markdown('<div class="mini">😎 BEBO</div>', unsafe_allow_html=True)
    st.button("➕ New Chat", on_click=new_chat, use_container_width=True)
    st.button("🗑️ Clear Chat", on_click=clear_chat, use_container_width=True)
    language = st.selectbox("🌐 Reply language", list(LANGUAGES))
    if st.session_state.past:
        st.caption("Earlier chats")
        for n, old in enumerate(st.session_state.past[:5]):
            st.button("💬 " + old[0]["content"][:28], key=f"past{n}",
                      on_click=open_chat, args=(n,), use_container_width=True)
    st.caption("🎙️ Speak or type. Press 🔊 Listen to hear a reply.")

prompt = st.chat_input("Bol bhi do… ask BEBO anything ✨", accept_audio=True)

picked = None
welcome = st.empty()
if not st.session_state.chat and not prompt:
    with welcome.container():
        st.markdown("""<div class="hero"><div class="logo">B</div>
<div class="title">BEBO</div>
<div class="tag">Desi dil. Savage wit. Smart jawab.</div>
<span class="pill">English</span><span class="pill">हिन्दी</span><span class="pill">ਪੰਜਾਬੀ</span>
</div>""", unsafe_allow_html=True)
        questions = ["🌤️ What is the weather in Ludhiana?",
                     "📰 पंजाब की आज की 3 बड़ी खबरें बताओ",
                     "😂 ਮੈਨੂੰ ਪਿਆਰ ਨਾਲ ਰੋਸਟ ਕਰੋ",
                     "📚 Make me a fun study plan"]
        columns = st.columns(2)
        for i, q in enumerate(questions):
            if columns[i % 2].button(q, key=f"card{i}", use_container_width=True):
                picked = q
else:
    st.markdown('<div class="mini">😎 BEBO</div>', unsafe_allow_html=True)

avatars = {"user": "🧑", "assistant": "😎"}
for i, m in enumerate(st.session_state.chat):
    with st.container(key=f"{m['role']}{i}"):
        with st.chat_message(m["role"], avatar=avatars[m["role"]]):
            st.write(m["content"])
            if m["role"] == "assistant" and st.button("🔊 Listen", key=f"listen{i}"):
                try:
                    with st.spinner("Bebo is clearing the throat..."):
                        st.audio(make_audio(m["content"]), format="audio/mp3",
                                 autoplay=True)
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

            typing = st.empty()
            typing.markdown('<div class="dots"><span></span><span></span><span></span></div>',
                            unsafe_allow_html=True)
            r = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[{"role": "system",
                           "content": f"{SYSTEM}\n{LANGUAGES[language]}\nNow: {today}"}]
                         + st.session_state.chat[-4:],
                tools=[{"type": "browser_search"}],
                tool_choice="auto",
                reasoning_effort="low")
            typing.empty()
            reply = re.sub(r"【.*?】", "", r.choices[0].message.content or "")
            st.session_state.chat.append({"role": "assistant", "content": reply})
            answered = True
    except Exception as e:
        st.error(f"Oho! Something went wrong: {e}")

    if answered:
        st.rerun()
