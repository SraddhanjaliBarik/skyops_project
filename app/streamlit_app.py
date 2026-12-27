import streamlit as st

from skyops.agent import chat
from skyops.tools import confirm_claim

st.set_page_config(page_title="SkyOps Copilot", page_icon="✈️")
st.title("✈️ SkyOps Copilot")
st.caption("Demo for the fictional airline SkyJet. Synthetic data. Not legal advice.")

st.session_state.setdefault("msgs", [])
st.session_state.setdefault("claim_id", None)

for m in st.session_state.msgs:
    st.chat_message(m["role"]).write(m["content"])

if prompt := st.chat_input("e.g. My PNR is ABC123 and my last name is Smith. Was my flight delayed?"):
    st.session_state.msgs.append({"role": "user", "content": prompt})
    with st.spinner("Thinking..."):
        r = chat(st.session_state.msgs)
    st.session_state.msgs.append({"role": "assistant", "content": r["answer"]})
    if r["draft_claim_id"]:
        st.session_state.claim_id = r["draft_claim_id"]
    st.rerun()

cid = st.session_state.claim_id
if cid and st.button(f"✅ Confirm claim {cid}"):
    st.session_state.msgs.append({"role": "assistant", "content": confirm_claim(cid)["message"]})
    st.session_state.claim_id = None
    st.rerun()