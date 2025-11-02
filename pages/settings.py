# pages/2_⚙️_Settings.py
import streamlit as st
import json

st.set_page_config(page_title="Settings", page_icon="⚙️", layout="wide")

st.markdown("## ⚙️ Configuration Settings")

# Agent configuration
st.markdown("### 🤖 Bedrock Agent Configuration")

col1, col2 = st.columns(2)

with col1:
    model = st.selectbox(
        "Foundation Model",
        ["anthropic.claude-3-5-sonnet-20241022-v2:0", "anthropic.claude-3-sonnet-20240229-v1:0"]
    )
    
    temperature = st.slider("Temperature", 0.0, 1.0, 0.1, 0.1)
    
    max_tokens = st.number_input("Max Tokens", 1000, 4000, 2000, 100)

with col2:
    auto_remediate = st.checkbox("Auto-Remediate (No approval)", value=False)
    
    notification_email = st.text_input("Notification Email", "admin@company.com")
    
    scan_frequency = st.selectbox("Scan Frequency", ["5 min", "15 min", "30 min", "1 hour"], index=1)

if st.button("💾 Save Configuration"):
    config = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "auto_remediate": auto_remediate,
        "notification_email": notification_email,
        "scan_frequency": scan_frequency
    }
    
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    st.success("✅ Configuration saved!")

# Compliance frameworks
st.markdown("---")
st.markdown("### 📋 Active Compliance Frameworks")

frameworks = {
    "ISO-27001": st.checkbox("ISO-27001", value=True),
    "PCI-DSS": st.checkbox("PCI-DSS", value=True),
    "GDPR": st.checkbox("GDPR", value=True),
    "HIPAA": st.checkbox("HIPAA", value=False),
    "SOC 2": st.checkbox("SOC 2", value=False)
}

# Detection rules
st.markdown("---")
st.markdown("### 🔍 Detection Rules")

rules = [
    {"rule": "Exposed Database Ports", "enabled": True, "severity": "Critical"},
    {"rule": "Missing Security Patches", "enabled": True, "severity": "High"},
    {"rule": "MFA Disabled", "enabled": True, "severity": "Medium"},
    {"rule": "Unencrypted Storage", "enabled": False, "severity": "High"},
]

for rule in rules:
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        st.checkbox(rule['rule'], value=rule['enabled'], key=rule['rule'])
    with col2:
        st.text(rule['severity'])
    with col3:
        st.button("Edit", key=f"edit_{rule['rule']}")
