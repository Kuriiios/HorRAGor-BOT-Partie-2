import asyncio
import httpx
import streamlit as st

# URL de votre API FastAPI (à adapter selon votre configuration Kedro/FastAPI)
FASTAPI_URL = "http://localhost:8000/api/chat"

st.set_page_config(page_title="HorRAGor BOT", page_icon="🩸", layout="centered")

st.title("🩸 HorRAGor BOT")
st.caption("Laissez-vous guider dans les méandres de l'horreur...")

# Initialisation de l'historique des messages dans la session Streamlit
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Bienvenue mortel... Quelle est votre question ?"}
    ]

# Affichage de l'historique des messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])


async def query_fastapi(user_question: str) -> str:
    payload = {"question": user_question}
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("http://localhost:8000/api/chat", json=payload, timeout=60.0)
            
            if response.status_code == 200:
                data = response.json()
                # On extrait la réponse et le verdict
                bot_response = data.get("response")
                verdict = data.get("verdict", {})
                
                # Optionnel : Afficher un bandeau si le juge donne une mauvaise note
                if not verdict.get("is_valid"):
                    return f"⚠️ *Le Juge a rejeté cette réponse (Note: {verdict.get('score')}/10). Justification : {verdict.get('justification')}*"
                
                return bot_response
            else:
                return f"Erreur API ({response.status_code})"
    except httpx.RequestError as exc:
        return f"Erreur de connexion : {exc}"

# Capture de la question de l'utilisateur
if user_input := st.chat_input("Posez votre question à vos risques et périls..."):
    
    # 1. Affichage immédiat du message de l'utilisateur
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    # 2. Zone de réflexion avec l'indicateur visuel (Loader)
    with st.chat_message("assistant"):
        with st.spinner("Le HorRAGor BOT consulte les grimoires..."):
            # Appel asynchrone de l'API
            api_response = asyncio.run(query_fastapi(user_input))
            st.write(api_response)
    
    # 3. Sauvegarde de la réponse de l'assistant dans l'historique
    st.session_state.messages.append({"role": "assistant", "content": api_response})