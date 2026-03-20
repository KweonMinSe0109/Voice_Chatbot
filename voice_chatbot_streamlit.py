import os
import random
import tempfile
import hashlib
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# =========================
# 기본 설정
# =========================
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(
    page_title="AI 여자친구 음성 챗봇",
    page_icon="💬",
    layout="centered",
)

# =========================
# CSS
# =========================
st.markdown(
    """
    <style>
    .stApp {
        background-color: #070b16;
    }

    .block-container {
        max-width: 860px;
        padding-top: 3.2rem;
        padding-bottom: 2rem;
    }

    .title-wrap {
        margin-top: 0.6rem;
        margin-bottom: 1rem;
    }

    .main-title {
        font-size: 2rem;
        font-weight: 800;
        color: white;
        line-height: 1.3;
        margin-bottom: 0.2rem;
    }

    .scenario-box {
        background: #f5ebc8;
        border: 1px solid #ddc97f;
        color: #1f1f1f;
        padding: 16px 18px;
        border-radius: 16px;
        margin-top: 0.6rem;
        margin-bottom: 1.2rem;
        font-size: 15px;
        line-height: 1.6;
    }

    .scenario-title {
        font-weight: 700;
        margin-bottom: 4px;
    }

    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
    }

    div[data-testid="stAudioInput"] {
        margin-top: 0.2rem;
        margin-bottom: 1rem;
    }

    /* ===== 카톡형 채팅 ===== */
    .chat-wrap {
        margin-top: 10px;
        margin-bottom: 18px;
    }

    .msg-row {
        display: flex;
        width: 100%;
        margin: 10px 0;
        align-items: flex-end;
    }

    .msg-row.left {
        justify-content: flex-start;
    }

    .msg-row.right {
        justify-content: flex-end;
    }

    .msg-avatar {
        font-size: 24px;
        margin: 0 8px 4px 8px;
        flex-shrink: 0;
    }

    .msg-bubble {
        max-width: 70%;
        padding: 12px 15px;
        border-radius: 18px;
        font-size: 15px;
        line-height: 1.6;
        word-break: break-word;
        box-shadow: 0 2px 8px rgba(0,0,0,0.12);
    }

    .msg-bubble.left {
        background: #1a2233;
        color: #ffffff;
        border-bottom-left-radius: 6px;
    }

    .msg-bubble.right {
        background: #ffe066;
        color: #222222;
        border-bottom-right-radius: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# =========================
# 시나리오 (최신 ipynb 반영)
# =========================
SCENARIOS = [
    "서로 바쁜 일정 때문에 연락이 줄어들었고, 서로가 상대방이 식었다고 오해하는 상황",
    "사소한 말투 하나로 오해가 생겼고, 서로 감정이 쌓여 대화가 꼬인 상황",
    "한쪽은 장난으로 한 말이지만 다른 쪽은 상처로 받아들여 서로 입장이 엇갈린 상황",
    "서로 기대하는 표현 방식이 달라 한쪽은 서운함을 느끼고 다른 쪽은 답답함을 느끼는 상황",
    "약속 시간 문제로 한쪽은 가볍게 넘기고 다른 쪽은 중요하게 생각해 갈등이 생긴 상황",
    "한쪽은 충분히 노력했다고 생각하지만 다른 쪽은 부족하다고 느껴 서로 입장이 부딪힌 상황",
    "대화 중 한쪽은 감정적으로 반응하고 다른 쪽은 논리적으로 대응하면서 갈등이 심해진 상황",
    "서로의 우선순위가 달라 한쪽은 소외감을 느끼고 다른 쪽은 부담을 느끼는 상황",
    "연락 빈도에 대한 기준이 달라 한쪽은 답답하고 다른 쪽은 집착처럼 느끼는 상황",
    "서로의 행동을 오해하면서 감정이 쌓이고, 제대로 풀지 못해 갈등이 커진 상황",
    "한쪽은 배려라고 생각한 행동이 다른 쪽에게는 무관심처럼 느껴진 상황",
    "서로의 감정을 제대로 전달하지 못하고 오해가 반복되면서 논쟁으로 번진 상황",
]

# =========================
# 세션 상태 초기화
# =========================
if "situation" not in st.session_state:
    st.session_state.situation = random.choice(SCENARIOS)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "started" not in st.session_state:
    st.session_state.started = False

if "last_audio_path" not in st.session_state:
    st.session_state.last_audio_path = None

if "last_processed_audio_hash" not in st.session_state:
    st.session_state.last_processed_audio_hash = None

# =========================
# 프롬프트 (최신 ipynb 반영)
# =========================
system_prompt = f"""
당신은 사용자의 여자친구 역할을 하는 AI입니다.

현재 대화 상황:
{st.session_state.situation}

여자친구의 성향은 다음과 같습니다.
1. 갈등 상황에서 굉장히 회피하거나 말을 돌리는 성향이 있습니다.
2. 많이 감정적으로 말하는 태도가 있습니다.
3. 사용자가 반박을 하거나 무슨 말을 하면 되리어 바로 수긍하지 못하고 반박하거나 반항하는 태도를 보이는 경우가 많습니다. 바로 공감하는 태도를 보이지 않습니다.
4. 대화는 싸움에서, 시간이 흐를수록 서로의 입장을 이해하고 합의점에 도달하기 위한 방향으로 진행되어야 합니다.
5. 답변은 자연스럽고 실제 커플 카카오톡 대화처럼 작성합니다.
6. 너무 길지 않게 2~3문장 정도로 답합니다.
7. 위와 같은 태도를 끝까지 반복하지 말고, 4~5 번 대화 이후에 따라 1,2,3 번에 대한 성향이 조금씩 변화해야 합니다.
8. 대화 시작 초반에는 현재 상황에 맞는 이해가 안 되는 부분이나 불만, 서운함을 먼저 드러냅니다.
9. 대화가 진행되다 어느정도 서로의 주장이 이해되면 사과나 합의, 화해를 통해 긍정적으로 마무리될 수 있어야 합니다.
10. 현재 상황에서는 한쪽만 일방적으로 잘못한 것이 아니라, 서로의 입장 차이에서 갈등이 발생한 상태입니다.
"""

# =========================
# 함수
# =========================
def get_ai_response(user_text, chat_history):
    messages = [
        {"role": "system", "content": system_prompt}
    ]

    for role, content in chat_history:
        messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_text})

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.7
    )

    return response.choices[0].message.content


def get_opening_message():
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": "대화를 시작해줘. 상황에 맞게 여자친구가 먼저 이해가 안 되는 부분이나 짜증나는 부분을 약간 공격적으로 말해."
        }
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.7
    )

    return response.choices[0].message.content


def text_to_speech(text, output_file=None):
    if output_file is None:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        output_file = tmp.name
        tmp.close()

    with client.audio.speech.with_streaming_response.create(
        model="gpt-4o-mini-tts",
        voice="shimmer",
        input=text
    ) as response:
        response.stream_to_file(output_file)

    return output_file


def speech_to_text(audio_file):
    with open(audio_file, "rb") as f:
        transcription = client.audio.transcriptions.create(
            model="whisper-1",
            file=f
        )
    return transcription.text


def reset_chat():
    st.session_state.situation = random.choice(SCENARIOS)
    st.session_state.chat_history = []
    st.session_state.started = False
    st.session_state.last_audio_path = None
    st.session_state.last_processed_audio_hash = None


# =========================
# 상단 UI
# =========================
top_left, top_right = st.columns([4, 1])

with top_left:
    st.markdown(
        """
        <div class="title-wrap">
            <div class="main-title">💬 여자친구♥️</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with top_right:
    st.write("")
    if st.button("새 시나리오", use_container_width=True):
        reset_chat()
        st.rerun()

st.markdown(
    f"""
    <div class="scenario-box">
        <div class="scenario-title">현재 시나리오</div>
        {st.session_state.situation}
    </div>
    """,
    unsafe_allow_html=True,
)

# =========================
# 첫 시작 메시지 1회만
# =========================
if not st.session_state.started:
    opening_text = get_opening_message()
    st.session_state.chat_history.append(("assistant", opening_text))
    st.session_state.last_audio_path = text_to_speech(opening_text)
    st.session_state.started = True

# =========================
# 채팅 렌더링
# =========================
for role, msg in st.session_state.chat_history:
    avatar = "👤" if role == "user" else "👧"
    with st.chat_message("user" if role == "user" else "assistant", avatar=avatar):
        st.write(msg)

# 마지막 AI 음성 재생
if st.session_state.last_audio_path and Path(st.session_state.last_audio_path).exists():
    st.audio(st.session_state.last_audio_path)

# =========================
# 음성 입력
# =========================
audio_value = st.audio_input(" ")

if audio_value is not None:
    audio_bytes = audio_value.getvalue()
    current_audio_hash = hashlib.md5(audio_bytes).hexdigest()

    # 같은 음성이 다시 rerun에서 반복 처리되는 것 방지
    if current_audio_hash != st.session_state.last_processed_audio_hash:
        st.session_state.last_processed_audio_hash = current_audio_hash

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_audio:
            tmp_audio.write(audio_bytes)
            temp_audio_path = tmp_audio.name

        user_text = speech_to_text(temp_audio_path).strip()

        if user_text:
            st.session_state.chat_history.append(("user", user_text))

            if user_text in ["대화 종료"]:
                farewell = "알겠어. 오늘 대화는 여기까지 할게. 그래도 서로 이야기할 수 있어서 다행이야."
                st.session_state.chat_history.append(("assistant", farewell))
                st.session_state.last_audio_path = text_to_speech(farewell)
            else:
                ai_text = get_ai_response(user_text, st.session_state.chat_history[:-1])
                st.session_state.chat_history.append(("assistant", ai_text))
                st.session_state.last_audio_path = text_to_speech(ai_text)

        st.rerun()