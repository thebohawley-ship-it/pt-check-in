import anthropic
import os
import json
import uuid
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="PT Check-In Pro", page_icon="💪", layout="wide")

CLIENTS_FILE = "clients.json"

# --- Persistence ---
def load_clients():
    if Path(CLIENTS_FILE).exists():
        with open(CLIENTS_FILE) as f:
            return json.load(f)
    return [
        {"id": str(uuid.uuid4()), "name": "Marcus", "goal": "run a 5K in under 30 minutes"},
        {"id": str(uuid.uuid4()), "name": "Priya",  "goal": "build upper body strength"},
        {"id": str(uuid.uuid4()), "name": "Devon",  "goal": "lose 15 pounds in 3 months"},
    ]

def save_clients(clients):
    with open(CLIENTS_FILE, "w") as f:
        json.dump(clients, f, indent=2)

# --- AI ---
def generate_checkin(client_name, fitness_goal):
    api_key = st.secrets.get("ANTHROPIC_API_KEY", None) or os.environ.get("ANTHROPIC_API_KEY")
    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system="You are an encouraging personal trainer who writes warm, motivating weekly check-in messages. Keep messages concise (3-4 sentences), personal, and action-oriented.",
        messages=[{
            "role": "user",
            "content": f"Write a weekly check-in message for my client {client_name}. Their goal is to {fitness_goal}."
        }]
    )
    return msg.content[0].text

# --- Session state init ---
if "clients" not in st.session_state:
    st.session_state.clients = load_clients()
if "messages" not in st.session_state:
    st.session_state.messages = {}
if "edit_id" not in st.session_state:
    st.session_state.edit_id = None

# --- Header ---
st.title("💪 PT Check-In Pro")
st.caption("Add and manage clients, generate personalized weekly messages, and edit before sending.")
st.divider()

tab1, tab2 = st.tabs(["👥 Clients", "📬 Check-Ins"])

# ============================================================
# TAB 1 — CLIENTS
# ============================================================
with tab1:
    st.subheader("Add a New Client")
    with st.form("add_client_form", clear_on_submit=True):
        col1, col2, col3 = st.columns([3, 4, 1])
        new_name = col1.text_input("Name", placeholder="e.g. Sarah")
        new_goal = col2.text_input("Fitness Goal", placeholder="e.g. complete a triathlon")
        submitted = col3.form_submit_button("Add", use_container_width=True)

        if submitted:
            if new_name.strip() and new_goal.strip():
                new_client = {"id": str(uuid.uuid4()), "name": new_name.strip(), "goal": new_goal.strip()}
                st.session_state.clients.append(new_client)
                save_clients(st.session_state.clients)
                st.success(f"✅ {new_name} added!")
                st.rerun()
            else:
                st.warning("Please fill in both fields.")

    st.divider()
    st.subheader(f"Your Clients ({len(st.session_state.clients)})")

    if not st.session_state.clients:
        st.info("No clients yet — add one above to get started.")
    else:
        for c in st.session_state.clients:
            with st.container(border=True):
                if st.session_state.edit_id == c["id"]:
                    # ---- Edit mode ----
                    col1, col2, col3, col4 = st.columns([3, 5, 1, 1])
                    edited_name = col1.text_input("Name", value=c["name"], key=f"ename_{c['id']}")
                    edited_goal = col2.text_input("Goal", value=c["goal"], key=f"egoal_{c['id']}")
                    if col3.button("💾 Save", key=f"save_{c['id']}", use_container_width=True):
                        c["name"] = edited_name.strip()
                        c["goal"] = edited_goal.strip()
                        st.session_state.edit_id = None
                        save_clients(st.session_state.clients)
                        st.rerun()
                    if col4.button("✕ Cancel", key=f"cancel_{c['id']}", use_container_width=True):
                        st.session_state.edit_id = None
                        st.rerun()
                else:
                    # ---- View mode ----
                    col1, col2, col3 = st.columns([7, 1, 1])
                    col1.markdown(f"**{c['name']}**  \n{c['goal']}")
                    if col2.button("Edit", key=f"edit_{c['id']}", use_container_width=True):
                        st.session_state.edit_id = c["id"]
                        st.rerun()
                    if col3.button("Delete", key=f"del_{c['id']}", use_container_width=True):
                        st.session_state.clients = [x for x in st.session_state.clients if x["id"] != c["id"]]
                        st.session_state.messages.pop(c["id"], None)
                        save_clients(st.session_state.clients)
                        st.rerun()

# ============================================================
# TAB 2 — CHECK-INS
# ============================================================
with tab2:
    if not st.session_state.clients:
        st.info("Add clients in the Clients tab first.")
    else:
        col1, col2 = st.columns([2, 5])
        if col1.button("⚡ Generate All Check-Ins", type="primary", use_container_width=True):
            for c in st.session_state.clients:
                with st.spinner(f"Writing for {c['name']}..."):
                    st.session_state.messages[c["id"]] = generate_checkin(c["name"], c["goal"])

        st.divider()

        for c in st.session_state.clients:
            with st.container(border=True):
                top_left, top_right = st.columns([7, 2])
                top_left.markdown(f"### {c['name']}")
                top_left.caption(f"🎯 Goal: {c['goal']}")

                btn_label = "🔄 Regenerate" if c["id"] in st.session_state.messages else "✍️ Generate"
                if top_right.button(btn_label, key=f"gen_{c['id']}", use_container_width=True):
                    with st.spinner(f"Writing for {c['name']}..."):
                        st.session_state.messages[c["id"]] = generate_checkin(c["name"], c["goal"])
                    st.rerun()

                if c["id"] in st.session_state.messages:
                    updated = st.text_area(
                        "Message — edit freely before sending:",
                        value=st.session_state.messages[c["id"]],
                        key=f"msg_{c['id']}",
                        height=130
                    )
                    st.session_state.messages[c["id"]] = updated

                    copy_col, _ = st.columns([2, 5])
                    copy_col.code(updated, language=None)
                else:
                    st.caption("No message yet — click Generate to create one.")
