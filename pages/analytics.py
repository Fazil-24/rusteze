# pages/1_📊_Analytics.py
import streamlit as st
import boto3
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Analytics", page_icon="📊", layout="wide")

st.markdown("## 📊 Advanced Analytics Dashboard")

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

# Time series chart
st.markdown("### 📈 Incidents Over Time")

# Mock time series data (in production, query from DynamoDB with timestamps)
dates = [(datetime.now() - timedelta(days=x)).strftime('%Y-%m-%d') for x in range(7, 0, -1)]
incident_counts = [3, 5, 2, 7, 4, 6, 8]

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=dates,
    y=incident_counts,
    mode='lines+markers',
    name='Incidents',
    line=dict(color='#1f77b4', width=3),
    marker=dict(size=10)
))
fig.update_layout(
    title="7-Day Incident Trend",
    xaxis_title="Date",
    yaxis_title="Incidents",
    height=400
)
st.plotly_chart(fig, use_container_width=True)

# Framework compliance
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🎯 Framework Compliance Score")
    
    frameworks_scores = {
        'ISO-27001': 98,
        'PCI-DSS': 95,
        'GDPR': 100,
        'HIPAA': 92
    }
    
    fig = go.Figure(go.Bar(
        x=list(frameworks_scores.keys()),
        y=list(frameworks_scores.values()),
        marker_color=['#00cc00' if v >= 95 else '#ff8c00' for v in frameworks_scores.values()]
    ))
    fig.update_layout(
        yaxis_range=[0, 100],
        yaxis_title="Compliance %",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("### ⏱️ Response Time Metrics")
    
    response_times = {
        'Detection': 15,
        'Analysis': 8,
        'Remediation': 120,
        'Evidence': 5
    }
    
    fig = go.Figure(go.Funnel(
        y=list(response_times.keys()),
        x=list(response_times.values()),
        textinfo="value+percent initial"
    ))
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

# Risk heatmap
st.markdown("### 🔥 Risk Heatmap")

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("#### Critical")
    st.error("🔴 2 Active")
with col2:
    st.markdown("#### High")
    st.warning("🟠 5 Active")
with col3:
    st.markdown("#### Medium")
    st.info("🟡 12 Active")
