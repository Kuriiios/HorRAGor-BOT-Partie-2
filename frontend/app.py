import asyncio
import streamlit as st
from services.api_client import ask_agent
import uuid


# =====================
# CONFIG
# =====================

st.set_page_config(
    page_title="HorRAGor BOT",
    page_icon="👻",
    layout="wide"
)

# =====================
# STYLE
# =====================

st.markdown(
    """
    <style>

    .main-title{
        text-align:center;
        font-size:42px;
        color:#8b0000;
        font-weight:bold;
        margin-bottom:10px;
    }

    .subtitle{
        text-align:center;
        color:#bcbcbc;
        margin-bottom:25px;
    }

    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class='main-title'>👻 HorRAGor BOT</div>
    <div class='subtitle'>Votre expert IA du cinéma d'horreur</div>
    """,
    unsafe_allow_html=True
)


# =====================
# SESSION STATE
# =====================

if "conversations" not in st.session_state:
    st.session_state.conversations = {
        "chat_1": {
            "title": "Nouvelle conversation",
            "messages": []
        }
    }

if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = "chat_1"


def get_messages():
    return st.session_state.conversations[
        st.session_state.current_chat_id
    ]["messages"]


# =====================
# SIDEBAR
# =====================

with st.sidebar:

    st.title("🎬 HorRAGor BOT")
    st.markdown("---")

    # ➕ NEW CHAT
    if st.button("➕ Nouvelle conversation"):

        new_id = str(uuid.uuid4())[:8]

        st.session_state.conversations[new_id] = {
            "title": "Nouvelle conversation",
            "messages": []
        }

        st.session_state.current_chat_id = new_id
        st.rerun()

    st.markdown("### 💬 Conversations")

    # LIST CHAT
    for chat_id, chat_data in st.session_state.conversations.items():

        if st.button(chat_data["title"], key=f"chat_{chat_id}"):

            st.session_state.current_chat_id = chat_id
            st.rerun()

    st.markdown("---")

    # RESET
    if st.button("🗑️ Reset tout"):

        st.session_state.conversations = {
            "chat_1": {
                "title": "Nouvelle conversation",
                "messages": []
            }
        }

        st.session_state.current_chat_id = "chat_1"
        st.rerun()


# =====================
# CHAT DISPLAY
# =====================

messages = get_messages()

for msg in messages:

    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# =====================
# INPUT
# =====================

prompt = st.chat_input("Pose ta question sur les films d'horreur...")


# =====================
# LOGIC
# =====================

if prompt:

    messages = get_messages()

    # 🧠 TITRE AUTO (premier message uniquement)
    if len(messages) == 0:
        st.session_state.conversations[
            st.session_state.current_chat_id
        ]["title"] = prompt[:35]

    # USER MESSAGE
    messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    # ASSISTANT RESPONSE
    with st.chat_message("assistant"):

        with st.spinner("👻 Le HorRAGor réfléchit..."):

            try:
                result = asyncio.run(ask_agent(prompt))
                answer = result.get("response", "Aucune réponse reçue.")

            except Exception as e:
                answer = f"❌ Erreur API : {str(e)}"

            st.markdown(answer)

    # SAVE ASSISTANT
    messages.append({
        "role": "assistant",
        "content": answer
    })