import sys
import asyncio

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from dotenv import load_dotenv
import os
import streamlit as st
import hashlib

# Firebase
import firebase_admin
from firebase_admin import credentials, db

from browser_use import Agent, Browser, ChatBrowserUse

load_dotenv()

# ---------------- FIREBASE SETUP ---------------- #

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if not firebase_admin._apps:
    cred = credentials.Certificate(os.path.join(BASE_DIR, "firebase_key.json"))
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://web-genie-b1a9a-default-rtdb.firebaseio.com/'
    })

# ---------------- AUTH FUNCTIONS ---------------- #

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register(username, password):
    ref = db.reference("users")

    if ref.child(username).get():
        return False

    ref.child(username).set({
        "password": hash_password(password)
    })
    return True

def login(username, password):
    ref = db.reference(f"users/{username}")
    user = ref.get()

    if user and user["password"] == hash_password(password):
        return True
    return False

# ---------------- AGENT ---------------- #

async def run_agent(task):
    browser = Browser(use_cloud=False, headless=False)
    llm = ChatBrowserUse()
    agent = Agent(task=task, llm=llm, browser=browser)
    await agent.run()

# ---------------- UI ---------------- #

st.set_page_config(page_title="Web Genie", page_icon="🤖", layout="wide")

st.markdown("""
<style>

/* REMOVE TOP WHITE SPACE */
html, body, [class*="css"]  {
    margin: 0 !important;
    padding: 0 !important;
}

/* Hide Streamlit header */
header {visibility: hidden;}
footer {visibility: hidden;}
#MainMenu {visibility: hidden;}

/* FULL BACKGROUND */
.stApp {
    background: linear-gradient(135deg, #200122, #6f0000);
    min-height: 100vh;
}

/* Center content */
.main > div {
    display: flex;
    justify-content: center;
    align-items: center;
}

/* Glass card */
.block-container {
    max-width: 500px;
    width: 100%;
    background: rgba(0, 0, 0, 0.65);
    padding: 2rem;
    border-radius: 20px;
    backdrop-filter: blur(15px);
    box-shadow: 0px 0px 30px rgba(255,0,0,0.6);
}

/* WHITE TEXT */
h1, h2, h3, label, p, span, div {
    color: white !important;
}

/* Placeholder */
::placeholder {
    color: #ddd !important;
}

/* Inputs */
.stTextInput input, .stTextArea textarea {
    border-radius: 12px;
    padding: 10px;
    border: none;
}

/* Buttons */
.stButton button {
    border-radius: 12px;
    background: linear-gradient(45deg, #ff0000, #ff7300);
    color: white;
    font-weight: bold;
    border: none;
    width: 100%;
    transition: 0.3s;
}

.stButton button:hover {
    transform: scale(1.05);
}

/* Tabs */
.stTabs [role="tab"] {
    color: white;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)

# ---------------- SESSION ---------------- #

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ---------------- LOGIN ---------------- #

if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align:center;'>🤖 Web Genie</h1>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔑 Login", "🆕 Register"])

    with tab1:
        username = st.text_input("👤 Username")
        password = st.text_input("🔒 Password", type="password")

        if st.button("🚀 Login"):
            if login(username, password):
                st.session_state.logged_in = True
                st.session_state.user = username
                st.success("Login successful")
                st.rerun()
            else:
                st.error("Invalid credentials")

    with tab2:
        new_user = st.text_input("👤 New Username")
        new_pass = st.text_input("🔒 New Password", type="password")

        if st.button("✨ Register"):
            if register(new_user, new_pass):
                st.success("Registered successfully")
            else:
                st.error("User already exists")

# ---------------- MAIN ---------------- #

else:
    st.markdown("<h1 style='text-align:center;'>🤖 Web Genie</h1>", unsafe_allow_html=True)
    st.write(f"Welcome **{st.session_state.user}** 👋")

    task = st.text_area(
        "📝 Enter your task",
        placeholder="Open amazon → search laptop → add first item to cart"
    )

    if st.button("⚡ Run Automation"):
        if task.strip():
            with st.spinner("Running..."):
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(run_agent(task))
            st.success("Done!")

    if st.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.rerun()