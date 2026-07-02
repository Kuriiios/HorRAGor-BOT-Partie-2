import re
import inspect
import asyncio
import streamlit as st
from services.api_client import ask_agent
import uuid


# =====================
# PAGE CONFIG
# =====================

st.set_page_config(
    page_title="HorRAGor BOT",
    page_icon="👻",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================
# CUSTOM STYLING
# =====================

st.markdown(
    """
    <style>
    /* Custom chat styling */
    .chat-message {
        padding: 1.5rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        display: flex;
        flex-direction: column;
    }
    
    .chat-message.user {
        background-color: #1b1f24;
        border-left: 3px solid #8b0000;
    }
    
    .chat-message.assistant {
        background-color: #0f1419;
        border-left: 3px solid #e2e8f0;
    }
    
    /* Main title styling */
    .main-title {
        text-align: center;
        font-size: 3rem;
        color: #8b0000;
        font-weight: bold;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.8);
    }
    
    /* Subtitle styling */
    .subtitle {
        text-align: center;
        color: #bcbcbc;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Verdict badges */
    .verdict-accepted {
        color: #4CAF50;
        font-weight: bold;
    }
    
    .verdict-rejected {
        color: #F44336;
        font-weight: bold;
    }
    
    /* Loading indicator */
    .loading-text {
        color: #8b0000;
        font-weight: bold;
        animation: blink 1.5s infinite;
    }
    
    @keyframes blink {
        0%, 49%, 100% { opacity: 1; }
        50%, 99% { opacity: 0.5; }
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        color: #e2e8f0;
    }
    
    .streamlit-expanderHeader:hover {
        color: #8b0000;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# =====================
# HEADER
# =====================

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    st.markdown('<div class="main-title">👻 HorRAGor BOT</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Votre expert IA du cinéma d\'horreur</div>', unsafe_allow_html=True)


# =====================
# SESSION STATE INITIALIZATION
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

if "loading" not in st.session_state:
    st.session_state.loading = False

if "last_movie_title" not in st.session_state:
    st.session_state.last_movie_title = None


def get_messages():
    """Récupère les messages de la conversation actuelle"""
    return st.session_state.conversations[
        st.session_state.current_chat_id
    ]["messages"]


def add_message(role: str, content: str):
    """Ajoute un message à la conversation"""
    messages = get_messages()
    messages.append({
        "role": role,
        "content": content
    })


def format_assistant_response(answer: str, movie_title: str | None = None) -> str:
    """Nettoie les réponses brutes du backend pour un rendu plus conversationnel."""
    if not answer:
        return "Je n'ai pas pu générer de réponse pour le moment."

    text = answer.strip()

    # Supprime les sections techniques souvent générées par le prompt.
    text = re.sub(r"Question\s*:\s*.*?(\n\n|$)", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"Contexte film\s*:\s*.*?(?=Informations brutes connues\s*:|$)", "", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"Informations brutes connues\s*:\s*", "", text, flags=re.IGNORECASE)

    # Simplifie quelques labels récurrents.
    replacements = {
        "Titre du film :": "Titre :",
        "Âge du film :": "Âge :",
        "Note moyenne :": "Note :",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)

    # Enlève les séparateurs visuels techniques.
    text = text.replace("\n\n---\n\n", "\n\n")
    text = text.replace("\n---\n", "\n")
    text = text.replace("\n\n- ", "\n- ")

    # Compacte les lignes vides multiples.
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    # Reformate les réponses type "fiche technique" en texte naturel.
    is_metadata_style = "Titre :" in text and "Synopsis :" in text
    if is_metadata_style:
        title = re.search(r"Titre\s*:\s*(.+)", text)
        year = re.search(r"Année\s*:\s*(.+)", text)
        director = re.search(r"Réalisateur\s*:\s*(.+)", text)
        genre = re.search(r"Genre\s*:\s*(.+)", text)
        rating = re.search(r"Note\s*:\s*(.+)", text)
        synopsis = re.search(r"Synopsis\s*:\s*(.+)", text, flags=re.DOTALL)

        movie = (title.group(1).strip() if title else movie_title) or "ce film"
        details = []
        if year and year.group(1).strip().lower() not in {"inconnue", "none"}:
            details.append(f"sorti en {year.group(1).strip()}")
        if director and director.group(1).strip().lower() not in {"inconnu", "none"}:
            details.append(f"réalisé par {director.group(1).strip()}")
        if genre and genre.group(1).strip().lower() not in {"inconnu", "none"}:
            details.append(f"dans le genre {genre.group(1).strip()}")
        if rating and rating.group(1).strip().lower() not in {"non renseignée", "none"}:
            details.append(f"avec une note de {rating.group(1).strip()}")

        intro = f"Voici ce que je peux vous dire sur {movie}"
        if details:
            intro += " : " + ", ".join(details) + "."
        else:
            intro += "."

        synopsis_text = synopsis.group(1).strip() if synopsis else ""
        if synopsis_text:
            text = f"{intro}\n\nSynopsis : {synopsis_text}"
        else:
            text = intro

    # Ajoute une introduction légère pour les réponses non structurées.
    elif movie_title and not text.lower().startswith("voici"):
        text = f"Voici ma réponse sur {movie_title} :\n\n{text}"

    return text


def normalize_user_prompt(user_prompt: str) -> str:
    """Normalise légèrement les formulations courantes pour améliorer la compréhension côté backend."""
    prompt = (user_prompt or "").strip()
    if not prompt:
        return prompt

    replacements = {
        "quelle film": "quel film",
        "quelle films": "quels films",
        "tu me conseille": "tu me conseilles",
        "tu conseille": "tu conseilles",
        "parle moi": "parle-moi",
        "a propos": "à propos",
        "ca": "ça",
    }

    lowered = prompt.lower()
    for src, dst in replacements.items():
        lowered = re.sub(rf"\b{re.escape(src)}\b", dst, lowered)

    # Restaure la ponctuation minimale si absente.
    lowered = lowered.strip()
    if lowered and lowered[-1] not in {"?", "!", "."}:
        if lowered.startswith(("quel", "quels", "quelle", "quelles", "qui", "où", "quand", "comment", "pourquoi")):
            lowered += " ?"

    return lowered


def build_effective_question(user_prompt: str) -> str:
    """Injecte un contexte de film si la question est vague et qu'un film précédent est connu."""
    prompt = (user_prompt or "").strip()
    last_movie = st.session_state.get("last_movie_title")
    if not prompt or not last_movie:
        return prompt

    lowered = prompt.lower()
    vague_markers = [
        "ce film",
        "ceci",
        "ça",
        "ca",
        "le film",
        "quel film",
        "quelle film",
        "tu me conseilles",
        "tu conseille",
        "me conseilles",
    ]

    if any(marker in lowered for marker in vague_markers):
        return f"{prompt} (film de référence : {last_movie})"

    return prompt


# =====================
# SIDEBAR - CONVERSATION MANAGEMENT
# =====================

with st.sidebar:
    st.title("🎬 Menu HorRAGor")
    st.markdown("---")

    # New conversation button
    if st.button("➕ Nouvelle conversation", use_container_width=True):
        new_id = f"chat_{str(uuid.uuid4())[:8]}"
        st.session_state.conversations[new_id] = {
            "title": "Nouvelle conversation",
            "messages": []
        }
        st.session_state.current_chat_id = new_id
        st.rerun()

    st.markdown("### 💬 Conversations actives")
    
    # List conversations
    conversations_list = list(st.session_state.conversations.items())
    for chat_id, chat_data in conversations_list:
        col1, col2, col3 = st.columns([0.7, 0.15, 0.15])
        
        with col1:
            button_text = chat_data["title"][:30]
            is_active = chat_id == st.session_state.current_chat_id
            button_color = "🔴" if is_active else "⚫"
            
            if st.button(f"{button_color} {button_text}", key=f"select_{chat_id}", use_container_width=True):
                st.session_state.current_chat_id = chat_id
                st.rerun()
    
    st.markdown("---")
    
    # Reset button
    if st.button("🗑️ Réinitialiser toutes les conversations", use_container_width=True):
        st.session_state.conversations = {
            "chat_1": {
                "title": "Nouvelle conversation",
                "messages": []
            }
        }
        st.session_state.current_chat_id = "chat_1"
        st.rerun()
    
    st.markdown("---")
    st.markdown("""
    ### ℹ️ À propos
    
    **HorRAGor BOT** est un agent IA conversationnel spécialisé dans l'univers de l'horreur.
    
    - 🎬 Films, séries, animes
    - 📚 Littérature de l'horreur
    - 🎮 Jeux vidéo horrifiques
    - 🔍 Recherche par similarité
    - 📊 Recommandations intelligentes
    
    Posez vos questions pour découvrir l'univers de l'horreur!
    """)


# =====================
# MAIN CONTENT AREA
# =====================

# Display chat messages
messages = get_messages()

if len(messages) == 0:
    st.info("👻 Commencez une conversation en posant une question sur les films d'horreur!")

for msg in messages:
    role = msg["role"]
    content = msg["content"]
    
    with st.chat_message(role, avatar="👤" if role == "user" else "👻"):
        st.markdown(content)


# =====================
# CHAT INPUT & PROCESSING
# =====================

prompt = st.chat_input("Pose ta question sur les films d'horreur...", key="chat_input")

if prompt:
    prompt = normalize_user_prompt(prompt)

    # Validate input length
    if len(prompt.strip()) < 5:
        st.warning("⚠️ La question doit contenir au moins 5 caractères.")
    else:
        # Add user message to history
        add_message("user", prompt)
        
        # Update conversation title if first message
        messages = get_messages()
        if len(messages) == 1:
            st.session_state.conversations[
                st.session_state.current_chat_id
            ]["title"] = prompt[:40]
        
        # Display user message immediately
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
        
        # Process with agent
        with st.chat_message("assistant", avatar="👻"):
            # Loading indicator
            loading_placeholder = st.empty()
            response_placeholder = st.empty()
            details_placeholder = st.empty()
            
            try:
                with loading_placeholder.container():
                    st.markdown('<div class="loading-text">👻 Le HorRAGor réfléchit...</div>', unsafe_allow_html=True)
                
                # Call backend API
                effective_prompt = build_effective_question(prompt)
                result = ask_agent(effective_prompt)
                if inspect.isawaitable(result):
                    # Garde-fou: certains reloads Streamlit peuvent garder une ancienne version async.
                    result = asyncio.run(result)

                if not isinstance(result, dict):
                    raise RuntimeError("Réponse backend inattendue (format non JSON).")
                
                # Extract response data
                answer = result.get("response", "Aucune réponse reçue.")
                verdict = result.get("verdict", "rejected")
                detail = result.get("detail", "")
                movie_id = result.get("movie_id")
                movie_title = result.get("movie_title")
                tool_action = result.get("tool_action")
                tool_output = result.get("tool_output")
                success = result.get("success", False)

                if movie_title:
                    st.session_state.last_movie_title = movie_title

                formatted_answer = format_assistant_response(answer, movie_title)
                
                # Clear loading message
                loading_placeholder.empty()
                
                # Display answer
                with response_placeholder.container():
                    if success:
                        st.markdown(formatted_answer)
                    else:
                        st.error(f"❌ {formatted_answer}")
                
                # Display detailed information in expander
                with details_placeholder.container():
                    if movie_title or movie_id or tool_action or detail:
                        with st.expander("🔍 Détails de la réponse"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                if movie_title:
                                    st.markdown(f"**🎬 Titre :** {movie_title}")
                                if movie_id:
                                    st.markdown(f"**🆔 ID :** {movie_id}")
                                if tool_action:
                                    st.markdown(f"**🔧 Outil :** {tool_action}")
                            
                            with col2:
                                verdict_class = "verdict-accepted" if verdict == "accepted" else "verdict-rejected"
                                st.markdown(f'<div class="{verdict_class}">**✓ Verdict :** {verdict}</div>', unsafe_allow_html=True)
                                if detail:
                                    st.markdown(f"**📝 Détail :** {detail}")
                            
                            if tool_output:
                                st.markdown("---")
                                st.markdown(f"**📤 Résultat de l'outil :**\n{tool_output}")
                
                # Save assistant response
                add_message("assistant", formatted_answer)
                
            except Exception as e:
                loading_placeholder.empty()
                detail = str(e).strip()
                if not detail:
                    detail = f"{type(e).__name__}"
                error_msg = f"❌ Erreur lors de la communication avec l'API: {detail}"
                response_placeholder.error(error_msg)
                add_message("assistant", error_msg)
        
        st.rerun()