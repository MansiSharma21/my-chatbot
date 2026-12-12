import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from openai import OpenAI
from gtts import gTTS

st.set_page_config(page_title="Bebo", page_icon="😎")

st.markdown("""<style>
[data-testid="stAppViewContainer"] {background: linear-gradient(160deg,#fdf2f8,#eef2ff,#ecfeff);}
[data-testid="stSidebar"] {background: linear-gradient(180deg,#ede9fe,#fce7f3);}
.banner {background: linear-gradient(90deg,#7c3aed,#db2777,#ea580c); color:white;
         padding:22px; border-radius:20px; text-align:center; margin-bottom:18px;}
.banner h1 {color:white; margin:0; padding:0;}
[data-testid="stChatMessage"] {background:white; border-radius:18px; padding:14px;
         border-left:6px solid #7c3aed; box-shadow:0 4px 12px rgba(124,58,237,.15);}
.stButton button {width:100%; border-radius:25px; border:2px solid #db2777; background:white;}
.stButton button:hover {background:#db2777; color:white;}
</style>
<div class="banner"><h1>😎 Meet Bebo</h1>
Your witty Punjabi dost • English • हिन्दी • ਪੰਜਾਬੀ</div>""", unsafe_allow_html=True)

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

Reply in the language of the user's LATEST message: English question, English answer;
Hindi or Hinglish, answer in Devanagari; Punjabi, answer in Gurmukhi.
For weather, news, prices, scores or anything recent, always use browser search,
and say what date or time the information is from. Never make up facts. Keep answers short."""


def voice_language(text):
    if any("\u0a00" <= ch <= "\u0a7f" for ch in text):
        return "pa"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    return "en"


if "chat" not in st.session_state:
    st.session_state.chat = []

with st.sidebar:
    st.header("⚙️ Settings")
    read_aloud = st.toggle("🔊 Read replies aloud", value=True)
    if st.button("🗑️ New chat"):
        st.session_state.chat = []
    st.info("💡 Type your question, or tap the mic and speak.")

avatars = {"user": "🧑", "assistant": "😎"}
for m in st.session_state.chat:
    st.chat_message(m["role"], avatar=avatars[m["role"]]).write(m["content"])

prompt = st.chat_input("✨ Type or record your question", accept_audio=True)

picked = None
examples = st.empty()
if not st.session_state.chat and not prompt:
    with examples.container():
        st.subheader("👋 Try one of these")
        for q in ["🌤️ What is the weather in Ludhiana?",
                  "📰 पंजाब की आज की 3 बड़ी खबरें बताओ",
                  "📚 ਮੈਨੂੰ ਪੜ੍ਹਾਈ ਲਈ ਕੁਝ ਸੁਝਾਅ ਦਿਓ"]:
            if st.button(q):
                picked = q

if prompt or picked:
    examples.empty()
    try:
        text = picked or prompt.text
        if prompt and prompt.audio:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("speech.wav", prompt.audio.getvalue())).text
        if not text:
            st.stop()

        st.chat_message("user", avatar="🧑").write(text)
        st.session_state.chat.append({"role": "user", "content": text})
        today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y, %I:%M %p IST")

        with st.chat_message("assistant", avatar="😎"):
            with st.spinner("😎 Bebo is cooking a reply..."):
                r = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[{"role": "system", "content": f"{SYSTEM}\nNow: {today}"}]
                             + st.session_state.chat[-4:],
                    tools=[{"type": "browser_search"}],
                    tool_choice="auto",
                    reasoning_effort="low")
            reply = re.sub(r"【.*?】", "", r.choices[0].message.content or "")
            st.write(reply)
        st.session_state.chat.append({"role": "assistant", "content": reply})

        if read_aloud and reply:
            clean = re.sub(r"https?://\S+|[*#|]", "", reply)
            audio = io.BytesIO()
            gTTS(clean[:1000], lang=voice_language(clean)).write_to_fp(audio)
            st.audio(audio.getvalue(), format="audio/mp3", autoplay=True)
    except Exception as e:
        st.error(f"Something went wrong: {e}")
