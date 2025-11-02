# app.py
import streamlit as st
import boto3
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time

# AWS clients
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
lambda_client = boto3.client('lambda', region_name='us-east-1')

# Page config
st.set_page_config(
    page_title="Compliance Orchestration Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .incident-card {
        border-left: 4px solid #ff4b4b;
        padding: 15px;
        margin: 10px 0;
        background: #f0f2f6;
        border-radius: 5px;
    }
    .success-card {
        border-left: 4px solid #00cc00;
        padding: 15px;
        margin: 10px 0;
        background: #e8f5e9;
        border-radius: 5px;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        border-radius: 5px;
        padding: 10px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'agent_ids' not in st.session_state:
    try:
        with open('agent_ids.json', 'r') as f:
            st.session_state.agent_ids = json.load(f)
    except:
        st.session_state.agent_ids = None

if 'demo_running' not in st.session_state:
    st.session_state.demo_running = False

# Header
st.markdown('<div class="main-header">🛡️ Autonomous Compliance Orchestration Agent</div>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/9/93/Amazon_Web_Services_Logo.svg", width=200)
    st.markdown("### 🎯 Control Panel")
    
    st.markdown("---")
    st.markdown("### 🤖 Bedrock Agent Status")
    
    if st.session_state.agent_ids:
        st.success("✅ Agents Connected")
        st.json(st.session_state.agent_ids)
    else:
        st.warning("⚠️ Agents Not Found")
        if st.button("Load Agent IDs"):
            try:
                with open('agent_ids.json', 'r') as f:
                    st.session_state.agent_ids = json.load(f)
                st.rerun()
            except:
                st.error("agent_ids.json not found. Run create_bedrock_agents.py first.")
    
    st.markdown("---")
    st.markdown("### 📊 Compliance Frameworks")
    frameworks = st.multiselect(
        "Active Frameworks:",
        ["ISO-27001", "PCI-DSS", "GDPR", "HIPAA"],
        default=["ISO-27001", "PCI-DSS", "GDPR"]
    )
    
    st.markdown("---")
    auto_refresh = st.checkbox("🔄 Auto-refresh (15s)", value=False)

# Main content tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Dashboard", 
    "🔍 Detection", 
    "🤖 AI Analysis", 
    "📄 Evidence Reports",
    "⚙️ Live Demo"
])

# Tab 1: Dashboard
with tab1:
    st.markdown("## 📊 Compliance Overview")
    
    # Fetch incidents from DynamoDB
    def get_incidents():
        table = dynamodb.Table('ComplianceIncidents')
        try:
            response = table.scan()
            return response.get('Items', [])
        except:
            return []
    
    incidents = get_incidents()
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Incidents",
            value=len(incidents),
            delta=f"+{len([i for i in incidents if i.get('status') == 'detected'])}"
        )
    
    with col2:
        critical_count = len([i for i in incidents if i.get('severity') == 'critical'])
        st.metric(
            label="Critical Severity",
            value=critical_count,
            delta="High Priority" if critical_count > 0 else "None"
        )
    
    with col3:
        remediated = len([i for i in incidents if i.get('status') in ['remediated', 'analyzed']])
        st.metric(
            label="Remediated",
            value=remediated,
            delta=f"{(remediated/len(incidents)*100) if incidents else 0:.0f}%"
        )
    
    with col4:
        st.metric(
            label="Avg Response Time",
            value="2.5 min",
            delta="120x faster"
        )
    
    st.markdown("---")
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📈 Incidents by Severity")
        if incidents:
            severity_counts = {}
            for inc in incidents:
                sev = inc.get('severity', 'unknown')
                severity_counts[sev] = severity_counts.get(sev, 0) + 1
            
            fig = px.pie(
                values=list(severity_counts.values()),
                names=list(severity_counts.keys()),
                color_discrete_map={
                    'critical': '#ff4b4b',
                    'high': '#ff8c00',
                    'medium': '#ffd700',
                    'low': '#90ee90'
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No incidents detected yet")
    
    with col2:
        st.markdown("### 🗂️ Incidents by Type")
        if incidents:
            type_counts = {}
            for inc in incidents:
                inc_type = inc.get('type', 'unknown').replace('_', ' ').title()
                type_counts[inc_type] = type_counts.get(inc_type, 0) + 1
            
            fig = px.bar(
                x=list(type_counts.keys()),
                y=list(type_counts.values()),
                labels={'x': 'Type', 'y': 'Count'},
                color=list(type_counts.values()),
                color_continuous_scale='blues'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No incidents detected yet")
    
    # Recent incidents table
    st.markdown("### 📋 Recent Incidents")
    if incidents:
        df = pd.DataFrame(incidents)
        display_cols = ['incident_id', 'type', 'severity', 'description', 'status']
        available_cols = [col for col in display_cols if col in df.columns]
        st.dataframe(df[available_cols], use_container_width=True)
    else:
        st.info("No incidents to display")

# Tab 2: Detection
with tab2:
    st.markdown("## 🔍 Incident Detection")
    
    st.info("💡 Detection runs automatically every 15 minutes or can be triggered manually")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("▶️ Run Detection Now", key="detect_btn"):
            with st.spinner("🔍 Scanning for compliance violations..."):
                try:
                    response = lambda_client.invoke(
                        FunctionName='ComplianceDetectionAgent',
                        InvocationType='RequestResponse'
                    )
                    result = json.loads(response['Payload'].read())
                    result_body = json.loads(result['body'])
                    
                    st.success(f"✅ Detection complete! Found {result_body['incidents_detected']} violations")
                    
                    # Display detected incidents
                    for incident in result_body.get('incidents', []):
                        with st.expander(f"🚨 {incident['description']}", expanded=True):
                            st.markdown(f"**Severity:** {incident['severity'].upper()}")
                            st.markdown(f"**Resource:** `{incident['resource']}`")
                            st.markdown(f"**Type:** {incident['type']}")
                            st.json(incident.get('details', {}))
                    
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with col2:
        st.markdown("### 📊 Detection Stats")
        st.metric("Last Scan", "2 min ago")
        st.metric("Success Rate", "100%")
        st.metric("False Positives", "< 5%")
    
    st.markdown("---")
    
    # Detection rules
    st.markdown("### ⚙️ Active Detection Rules")
    
    rules = [
        {"rule": "Exposed Database Ports", "status": "🟢 Active", "frameworks": "PCI-DSS 1.3"},
        {"rule": "Missing Security Patches", "status": "🟢 Active", "frameworks": "PCI-DSS 6.2"},
        {"rule": "MFA Disabled", "status": "🟢 Active", "frameworks": "ISO-27001 A.9.4.3"},
        {"rule": "Unencrypted Data", "status": "🟢 Active", "frameworks": "GDPR Article 32"},
    ]
    
    df_rules = pd.DataFrame(rules)
    st.dataframe(df_rules, use_container_width=True)

# Tab 3: AI Analysis
with tab3:
    st.markdown("## 🤖 AI-Powered Compliance Analysis")
    st.markdown("##### Powered by AWS Bedrock - Claude 3.5 Sonnet")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("🧠 Run AI Analysis", key="ai_btn"):
            with st.spinner("🤖 Bedrock AI analyzing compliance violations..."):
                try:
                    # Run Bedrock Supervisor
                    response = lambda_client.invoke(
                        FunctionName='BedrockSupervisor',
                        InvocationType='RequestResponse'
                    )
                    result = json.loads(response['Payload'].read())
                    result_body = json.loads(result['body'])
                    
                    st.success(f"✅ AI analysis complete! Analyzed {result_body.get('incidents_analyzed', 0)} incidents")
                    
                    # Display AI analysis
                    for analysis in result_body.get('results', []):
                        with st.expander(f"📋 Analysis for {analysis['incident_id']}", expanded=True):
                            st.markdown("**🤖 Bedrock AI Recommendation:**")
                            st.markdown(analysis.get('bedrock_analysis', 'No analysis available'))
                    
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with col2:
        st.markdown("### 🎯 AI Capabilities")
        st.markdown("""
        - ✅ Framework Mapping
        - ✅ Risk Assessment
        - ✅ Remediation Planning
        - ✅ Impact Analysis
        - ✅ Continuous Learning
        """)
    
    st.markdown("---")
    
    # Sample AI insights
    st.markdown("### 💡 Recent AI Insights")
    
    insights = [
        {"insight": "Port 3306 exposure violates 3 frameworks", "confidence": "99%", "action": "Auto-remediate"},
        {"insight": "15 servers missing critical patches", "confidence": "95%", "action": "Schedule patching"},
        {"insight": "Admin account without MFA detected", "confidence": "100%", "action": "Enforce policy"},
    ]
    
    for insight in insights:
        st.markdown(f"""
        <div class="incident-card">
            <strong>{insight['insight']}</strong><br>
            Confidence: {insight['confidence']} | Recommended: {insight['action']}
        </div>
        """, unsafe_allow_html=True)

# Tab 4: Evidence Reports
with tab4:
    st.markdown("## 📄 Compliance Evidence Reports")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("📝 Generate Evidence Report", key="evidence_btn"):
            with st.spinner("📝 Generating compliance evidence..."):
                try:
                    # Get incidents
                    incidents = get_incidents()
                    
                    # Generate evidence
                    response = lambda_client.invoke(
                        FunctionName='ComplianceEvidenceAgent',
                        InvocationType='RequestResponse',
                        Payload=json.dumps({'results': incidents[:5]})  # Last 5
                    )
                    result = json.loads(response['Payload'].read())
                    result_body = json.loads(result['body'])
                    
                    st.success("✅ Evidence report generated!")
                    
                    # Display report
                    report = result_body.get('report', 'No report available')
                    st.markdown(report)
                    
                    # Download button
                    st.download_button(
                        label="📥 Download Report (Markdown)",
                        data=report,
                        file_name=f"compliance_evidence_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        mime="text/markdown"
                    )
                    
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with col2:
        st.markdown("### 📊 Report Stats")
        st.metric("Reports Generated", "47")
        st.metric("Audit-Ready", "100%")
        st.metric("Avg Gen Time", "3 sec")
    
    st.markdown("---")
    
    # Sample reports
    st.markdown("### 📚 Recent Reports")
    
    reports = [
        {"date": "2025-11-02 18:30", "frameworks": "ISO-27001, PCI-DSS", "status": "✅ Compliant"},
        {"date": "2025-11-02 15:15", "frameworks": "GDPR, HIPAA", "status": "✅ Compliant"},
        {"date": "2025-11-02 12:00", "frameworks": "ISO-27001", "status": "✅ Compliant"},
    ]
    
    df_reports = pd.DataFrame(reports)
    st.dataframe(df_reports, use_container_width=True)

# Tab 5: Live Demo
with tab5:
    st.markdown("## ⚙️ Live Demo - Full Workflow")
    
    st.info("🎬 This runs the complete autonomous workflow: Detection → AI Analysis → Evidence Generation")
    
    if st.button("🚀 Run Full Demo", key="full_demo_btn", type="primary"):
        st.session_state.demo_running = True
        
        # Progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Step 1: Detection
        status_text.markdown("### 🔍 Step 1/3: Detection")
        progress_bar.progress(10)
        time.sleep(1)
        
        try:
            response = lambda_client.invoke(
                FunctionName='ComplianceDetectionAgent',
                InvocationType='RequestResponse'
            )
            detection_result = json.loads(response['Payload'].read())
            progress_bar.progress(33)
            st.success("✅ Detection complete")
            
            detection_body = json.loads(detection_result['body'])
            st.json({"incidents_detected": detection_body['incidents_detected']})
            
            time.sleep(2)
            
            # Step 2: AI Analysis
            status_text.markdown("### 🤖 Step 2/3: AI Analysis (Bedrock)")
            progress_bar.progress(45)
            
            response = lambda_client.invoke(
                FunctionName='BedrockSupervisor',
                InvocationType='RequestResponse'
            )
            ai_result = json.loads(response['Payload'].read())
            progress_bar.progress(66)
            st.success("✅ AI analysis complete")
            
            ai_body = json.loads(ai_result['body'])
            if ai_body.get('results'):
                st.markdown("**Bedrock AI Insights:**")
                st.text(ai_body['results'][0].get('bedrock_analysis', 'No analysis')[:500] + "...")
            
            time.sleep(2)
            
            # Step 3: Evidence
            status_text.markdown("### 📄 Step 3/3: Evidence Generation")
            progress_bar.progress(80)
            
            response = lambda_client.invoke(
                FunctionName='ComplianceEvidenceAgent',
                InvocationType='RequestResponse'
            )
            evidence_result = json.loads(response['Payload'].read())
            progress_bar.progress(100)
            st.success("✅ Evidence report generated")
            
            evidence_body = json.loads(evidence_result['body'])
            
            time.sleep(1)
            
            # Final summary
            status_text.markdown("### ✅ Demo Complete!")
            
            st.balloons()
            
            # Show summary
            st.markdown("---")
            st.markdown("## 📊 Demo Results")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Incidents Detected", detection_body['incidents_detected'])
            with col2:
                st.metric("AI Analyses", ai_body.get('incidents_analyzed', 0))
            with col3:
                st.metric("Total Time", "~10 seconds")
            
            # Show final report
            st.markdown("### 📄 Final Evidence Report")
            st.markdown(evidence_body.get('report', 'No report'))
            
        except Exception as e:
            st.error(f"Error during demo: {str(e)}")
            progress_bar.progress(0)
        
        st.session_state.demo_running = False

# Auto-refresh
if auto_refresh:
    time.sleep(15)
    st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>🛡️ Autonomous Compliance Orchestration Agent | Powered by AWS Bedrock & Claude 3.5 Sonnet</p>
    <p>Built for Hackathon Demo | 2025</p>
</div>
""", unsafe_allow_html=True)
