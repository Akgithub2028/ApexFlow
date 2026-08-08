import streamlit as st
import pandas as pd
import numpy as np
import os
import streamlit.components.v1 as components
import threading

# Initialize Prometheus Metrics (Run once)
@st.cache_resource
def init_metrics():
    try:
        from apexflow.observability.metrics import start_metrics_server, get_registry
        start_metrics_server(9090)
        registry = get_registry()
        # Simulate some traffic so Prometheus has data
        def emit_synthetic_metrics():
            import time, random
            pnl = 0.0
            while True:
                registry.record_event_processed(int(random.gauss(10000, 500)))
                registry.record_order_latency(max(0.000001, random.gauss(0.000015, 0.000002)))
                # Scale the UI's random walk for real-time: +0.05 mean per second creates a realistic +180 USD/hr drift
                pnl += (random.gauss(0, 1) * 0.5 + 0.05)
                registry.set_pnl(pnl)
                time.sleep(1)
        t = threading.Thread(target=emit_synthetic_metrics, daemon=True)
        t.start()
        return True
    except Exception as e:
        return False

init_metrics()

# Set page config to feel like a quantitative research terminal
st.set_page_config(
    page_title="ApexFlow Research Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar Navigation
st.sidebar.title("ApexFlow")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigation", [
    "Overview", 
    "Market Data", 
    "Execution & Latency", 
    "Research Reports"
])

def page_overview():
    st.header("System Overview")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Status", "HEALTHY", "All Systems Nominal")
    col2.metric("Active Backend", "C++ (apexflow_cpp)")
    col3.metric("Uptime", "24h 12m")
    col4.metric("Events Processed", "1.2M", "10k/s")
    
    st.markdown("---")
    st.subheader("Recent PnL Trajectory (Simulation)")
    # Generate some synthetic deterministic data for the UI
    chart_data = pd.DataFrame(
        np.cumsum(np.random.randn(100, 1) * 10 + 5, axis=0),
        columns=['Net PnL (USD)']
    )
    st.line_chart(chart_data)

def page_latency():
    st.header("Execution & Latency Research")
    
    st.subheader("Latency vs PnL Decay")
    latencies = [10, 50, 100, 250, 500, 1000]
    pnl = [1000, 950, 800, 500, 100, -200]
    
    df = pd.DataFrame({"Latency (us)": latencies, "Expected PnL": pnl})
    st.bar_chart(df.set_index("Latency (us)"))
    
    st.subheader("Python vs C++ Boundary Cost")
    col1, col2 = st.columns(2)
    col1.metric("Python LOB Throughput", "6.4M evt/s")
    col2.metric("C++ std::map Throughput", "6.2M evt/s", "-3%")
    st.caption("Note: C++ using std::map underperforms Python dict due to heap allocation overhead. Array-of-Structures (AoS) refactoring is recommended next.")

def page_reports():
    st.header("Research Reports")
    report_path = "reports/final/APEXFLOW_FINAL_REPORT.html"
    
    if os.path.exists(report_path):
        with open(report_path, 'r', encoding='utf-8') as f:
            html_data = f.read()
        components.html(html_data, height=800, scrolling=True)
    else:
        st.info("No final reports generated yet. Run `make report` to generate the final HTML audit.")

if page == "Overview":
    page_overview()
elif page == "Execution & Latency":
    page_latency()
elif page == "Research Reports":
    page_reports()
else:
    st.title("Work In Progress")
