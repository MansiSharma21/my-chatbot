import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from openai import OpenAI
from gtts import gTTS

client = OpenAI(api_key=st.secrets["GROQ_API_KEY"],
                base_url="https://api.groq.com/openai/v1")

SYSTEM = """You are a helpful assistant who knows English, Hindi and Punjabi.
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


st.title("My AI Assistant")
st.caption("Ask in English, हिन्दी or ਪੰਜਾਬੀ. Type or speak.")
read_aloud = st.sidebar.checkbox("Read replies aloud", value=True)

if "chat" not in st.session_state:
    st.session_state.chat = []
for m in st.session_state.chat:
    st.chat_message(m["role"]).write(m["content"])

prompt = st.chat_input("Type or record your question", accept_audio=True)

if prompt:
    try:
        text = prompt.text
        if prompt.audio:
            text = client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=("speech.wav", prompt.audio.getvalue())).text
        if not text:
            st.stop()

        st.chat_message("user").write(text)
        st.session_state.chat.append({"role": "user", "content": text})
        today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %B %Y, %I:%M %p IST")

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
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
