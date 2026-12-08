import streamlit as st
import subprocess
import json
import time
import pandas as pd
import altair as alt
from datetime import datetime
from datetime import timedelta
import random
import re

st.set_page_config(
    page_title="Node Cluster Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for styling
st.markdown("""
<style>
    /* Custom styles for the entire dashboard */
    .main .block-container {
        padding-top: 1rem;
    }
    .stButton button {
        width: 100%;
    }
    .metric-box {
        background-color: #f8f9fa;
        border-radius: 5px;
        padding: 10px;
        margin-bottom: 10px;
        border-left: 4px solid #007bff;
    }
    
    /* Status color classes */
    .overloaded {
        color: #FFFFFF !important;
        background-color: #dc3545 !important;
    }
    .warning {
        color: #212529 !important;
        background-color: #ffc107 !important;
    }
    .overloaded-text {
        color: #dc3545 !important;
        font-weight: bold;
    }
    .warning-text {
        color: #ff8c00 !important;
        font-weight: bold;
    }
    
    /* Style for alert icons */
    .alert-icon { font-size: 16px; margin-right: 5px; }
    
    /* Card styles */
    .node-card {
        border: 1px solid #ccc;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        transition: all 0.3s ease;
        background-color: #f5f9ff;
    }
    .node-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        background-color: #e9f2ff;
    }
    .node-card.overloaded {
        border-left: 4px solid #dc3545 !important;
        background-color: #f8d7da !important;
    }
    .node-card.warning {
        border-left: 4px solid #ffc107 !important;
        background-color: #fff3cd !important;
    }
    
    /* Job info card styles */
    .job-card {
        border: 1px solid #ddd;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        transition: all 0.3s ease;
        background-color: #f9f9f9;
        color: black;
    }
    .job-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        background-color: #f0f0f0;
    }
    
    /* Reset all text coloring for base state */
    .job-card p {
        color: #333333;
    }
    .job-card p strong {
        color: #333333;
    }
    
    /* Resource status colors - with !important for priority */
    .job-card p.resource-critical {
        color: #dc3545 !important;
        font-weight: bold !important;
    }
    .job-card p.resource-warning {
        color: #ffc107 !important;
        font-weight: bold !important;
    }
    .job-card p.resource-critical strong {
        color: #dc3545 !important;
    }
    .job-card p.resource-warning strong {
        color: #ffc107 !important;
    }
    
    /* Alert box styles */
    .warning {
        color: #856404;
        background-color: #fff3cd;
        border-color: #ffeeba;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    .critical {
        color: #721c24;
        background-color: #f8d7da;
        border-color: #f5c6cb;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    
    /* Navigation elements */
    .nav-link {
        display: inline-block;
        padding: 0.5rem 1rem;
        margin: 0.5rem 0;
        background-color: #f0f0f0;
        border-radius: 4px;
        text-decoration: none;
        color: #333;
        transition: background-color 0.2s ease;
    }
    .nav-link:hover {
        background-color: #e0e0e0;
    }
</style>
""", unsafe_allow_html=True)

# Define etcd node endpoints
NODES = {
    "etcd1": "http://localhost:2379",
    "etcd2": "http://localhost:22379",
    "etcd3": "http://localhost:32379"
    # You can add more nodes here and the dashboard will scale dynamically
    # "etcd4": "http://localhost:42379",
    # ...
    # "etcd12": "http://localhost:122379"
}

# =================================
# DATA LAYER (BACKEND FUNCTIONS)
# =================================

# Function to run etcdctl command
def run_etcdctl(node, command):
    try:
        full_command = f"docker exec {node} etcdctl --endpoints=http://{node}:2379 {command}"
        result = subprocess.run(full_command, shell=True, capture_output=True, text=True)
        return result.stdout.strip(), result.returncode == 0
    except Exception as e:
        return str(e), False

# Function to get all keys with a specific prefix
def get_keys_with_prefix(node, prefix):
    keys_output, success = run_etcdctl(node, f"get {prefix} --prefix=true")
    if not success or not keys_output:
        return []
    
    # Parse the output - etcdctl returns key-value pairs as alternating lines
    lines = keys_output.splitlines()
    result = []
    
    i = 0
    while i < len(lines):
        if i + 1 < len(lines):
            key = lines[i]
            value = lines[i + 1]
            result.append((key, value))
        i += 2
    
    return result

# Function to check if node is healthy
def check_node_health(node_name):
    endpoint = NODES[node_name]
    try:
        full_command = f"curl -s {endpoint}/health"
        result = subprocess.run(full_command, shell=True, capture_output=True, text=True)
        response = result.stdout.strip()
        return "true" in response, response
    except Exception as e:
        return False, str(e)

# Function to get node metrics
def get_node_metrics(node_name):
    # Get allocated CPU metrics
    cpu_allocated_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/cpu/allocated")
    cpu_allocated = {}
    for key, value in cpu_allocated_keys:
        # Extract the job name from the key
        job_name = key.split('/')[-1]
        # Check if the job belongs to this node (should contain node name in job name)
        node_number = node_name.replace("etcd", "")
        if f"node{node_number}-" in job_name:
            cpu_allocated[job_name] = float(value)
    
    # Get memory allocated metrics
    memory_allocated_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/memory/allocated")
    memory_allocated = {}
    for key, value in memory_allocated_keys:
        job_name = key.split('/')[-1]
        node_number = node_name.replace("etcd", "")
        if f"node{node_number}-" in job_name:
            memory_allocated[job_name] = float(value)
    
    # Get disk allocated metrics
    disk_allocated_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/disk/allocated")
    disk_allocated = {}
    for key, value in disk_allocated_keys:
        job_name = key.split('/')[-1]
        node_number = node_name.replace("etcd", "")
        if f"node{node_number}-" in job_name:
            disk_allocated[job_name] = float(value)
    
    # Get CPU usage metrics
    cpu_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/cpu")
    cpu_data = {}
    for key, value in cpu_keys:
        # Extract the job name from the key
        job_name = key.split('/')[-1]
        # Check if the job belongs to this node (should contain node name in job name)
        node_number = node_name.replace("etcd", "")
        if f"node{node_number}-" in job_name:
            # Skip if this is an allocated key
            if '/allocated/' in key:
                continue
            # Skip if this is using the new usage/ path but isn't for this job specifically
            if '/usage/' in key and job_name not in key:
                continue
            cpu_data[job_name] = float(value)
    
    # Get memory metrics for this specific node
    memory_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/memory")
    memory_data = {}
    for key, value in memory_keys:
        job_name = key.split('/')[-1]
        node_number = node_name.replace("etcd", "")
        # Skip allocated or unrelated usage keys
        if '/allocated/' in key:
            continue
        if '/usage/' in key and job_name not in key:
            continue
        if f"node{node_number}-" in job_name:
            memory_data[job_name] = float(value)
    
    # Get disk metrics for this specific node
    disk_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/disk")
    disk_data = {}
    for key, value in disk_keys:
        job_name = key.split('/')[-1]
        node_number = node_name.replace("etcd", "")
        # Skip allocated or unrelated usage keys
        if '/allocated/' in key:
            continue
        if '/usage/' in key and job_name not in key:
            continue
        if f"node{node_number}-" in job_name:
            disk_data[job_name] = float(value)
    
    # Get jobs running on this specific node
    jobs_keys = get_keys_with_prefix(node_name, f"nodes/{node_name}/jobs")
    jobs_data = {}
    for key, value in jobs_keys:
        job_name = key.split('/')[-1]
        node_number = node_name.replace("etcd", "")
        if f"node{node_number}-" in job_name:
            jobs_data[job_name] = value
    
    return {
        "cpu": cpu_data,
        "memory": memory_data,
        "disk": disk_data,
        "jobs": jobs_data,
        "cpu_allocated": cpu_allocated,
        "memory_allocated": memory_allocated,
        "disk_allocated": disk_allocated
    }

# Function to check resource status (0=OK, 1=Warning, 2=Critical)
def check_resource_status(usage, allocated):
    if allocated == 0:  # Prevent division by zero
        return 0
    usage_percent = (usage / allocated) * 100
    if usage_percent >= 75:  # Changed from > to >= to catch exactly 75%
        return 2  # Critical
    elif usage_percent >= 65:  # Changed from > to >= to catch exactly 65%
        return 1  # Warning
    return 0  # OK

# Function to check if a resource is overloaded (usage > 75% of allocation)
def is_resource_overloaded(usage, allocated):
    if allocated == 0:  # Prevent division by zero
        return False
    return (usage / allocated) > 0.75

# Function to check if a resource is in warning state (usage > 65% of allocation)
def is_resource_warning(usage, allocated):
    if allocated == 0:  # Prevent division by zero
        return False
    usage_percent = (usage / allocated) * 100
    return 65 < usage_percent <= 75

# Function to check if a job has any overloaded resources and which ones
def check_job_resources(metrics, job_name):
    resource_status = {
        "cpu": 0,  # 0 = OK, 1 = Warning, 2 = Critical
        "memory": 0,
        "disk": 0,
        "has_warning": False,
        "has_critical": False
    }
    
    # Check CPU status
    if job_name in metrics.get("cpu_allocated", {}) and job_name in metrics.get("cpu", {}):
        cpu_usage = metrics["cpu"][job_name]
        cpu_allocated = metrics["cpu_allocated"][job_name]
        resource_status["cpu"] = check_resource_status(cpu_usage, cpu_allocated)
    
    # Check memory status
    if job_name in metrics.get("memory_allocated", {}) and job_name in metrics.get("memory", {}):
        memory_usage = metrics["memory"][job_name]
        memory_allocated = metrics["memory_allocated"][job_name]
        resource_status["memory"] = check_resource_status(memory_usage, memory_allocated)
    
    # Check disk status
    if job_name in metrics.get("disk_allocated", {}) and job_name in metrics.get("disk", {}):
        disk_usage = metrics["disk"][job_name]
        disk_allocated = metrics["disk_allocated"][job_name]
        resource_status["disk"] = check_resource_status(disk_usage, disk_allocated)
    
    # Set overall status flags
    resource_status["has_warning"] = any(status == 1 for status in [resource_status["cpu"], resource_status["memory"], resource_status["disk"]])
    resource_status["has_critical"] = any(status == 2 for status in [resource_status["cpu"], resource_status["memory"], resource_status["disk"]])
    
    return resource_status

# Function to check if a job has any overloaded resources
def is_job_overloaded(metrics, job_name):
    resource_status = check_job_resources(metrics, job_name)
    return resource_status["has_critical"]

# Function to check if a node is hosting any overloaded jobs and collect resource status
def check_node_status(node_metrics):
    node_status = {
        "resources": {
            "cpu": {"warning": 0, "critical": 0},
            "memory": {"warning": 0, "critical": 0},
            "disk": {"warning": 0, "critical": 0}
        },
        "has_warning": False,
        "has_critical": False,
        "overloaded_jobs": []
    }
    
    for job_name in node_metrics.get("jobs", {}):
        resource_status = check_job_resources(node_metrics, job_name)
        
        # Track resource status across the node
        if resource_status["cpu"] == 1:
            node_status["resources"]["cpu"]["warning"] += 1
        elif resource_status["cpu"] == 2:
            node_status["resources"]["cpu"]["critical"] += 1
        
        if resource_status["memory"] == 1:
            node_status["resources"]["memory"]["warning"] += 1
        elif resource_status["memory"] == 2:
            node_status["resources"]["memory"]["critical"] += 1
        
        if resource_status["disk"] == 1:
            node_status["resources"]["disk"]["warning"] += 1
        elif resource_status["disk"] == 2:
            node_status["resources"]["disk"]["critical"] += 1
        
        # Track if this job has any issues
        if resource_status["has_warning"] or resource_status["has_critical"]:
            node_status["has_warning"] |= resource_status["has_warning"]
            node_status["has_critical"] |= resource_status["has_critical"]
            
            if resource_status["has_critical"]:
                node_status["overloaded_jobs"].append(job_name)
    
    return node_status

# Function to check if a node is hosting any overloaded jobs
def is_node_overloaded(node_metrics):
    node_status = check_node_status(node_metrics)
    return node_status["has_critical"]

# Function to get all nodes metrics with direct checking of resource status
def get_all_nodes_metrics():
    all_metrics = {}
    for node_name in NODES.keys():
        is_healthy, _ = check_node_health(node_name)
        metrics = get_node_metrics(node_name) if is_healthy else {}
        
        # Check if this node has any overloaded jobs with direct percentage calculation
        is_node_critical = False
        is_node_warning = False
        
        if is_healthy:
            # Check each job on this node
            for job_name in metrics.get("jobs", {}):
                if job_name in metrics.get("cpu_allocated", {}) and job_name in metrics.get("cpu", {}):
                    cpu_usage = metrics["cpu"][job_name]
                    cpu_allocated = metrics["cpu_allocated"][job_name]
                    cpu_percentage = (cpu_usage / cpu_allocated * 100) if cpu_allocated > 0 else 0
                    if cpu_percentage >= 75:
                        is_node_critical = True
                    elif cpu_percentage >= 65:
                        is_node_warning = True
                
                if job_name in metrics.get("memory_allocated", {}) and job_name in metrics.get("memory", {}):
                    memory_usage = metrics["memory"][job_name]
                    memory_allocated = metrics["memory_allocated"][job_name]
                    memory_percentage = (memory_usage / memory_allocated * 100) if memory_allocated > 0 else 0
                    if memory_percentage >= 75:
                        is_node_critical = True
                    elif memory_percentage >= 65:
                        is_node_warning = True
                
                if job_name in metrics.get("disk_allocated", {}) and job_name in metrics.get("disk", {}):
                    disk_usage = metrics["disk"][job_name]
                    disk_allocated = metrics["disk_allocated"][job_name]
                    disk_percentage = (disk_usage / disk_allocated * 100) if disk_allocated > 0 else 0
                    if disk_percentage >= 75:
                        is_node_critical = True
                    elif disk_percentage >= 65:
                        is_node_warning = True
        
        # Store results
        all_metrics[node_name] = {
            "healthy": is_healthy,
            "metrics": metrics,
            "has_critical": is_node_critical,
            "has_warning": is_node_warning and not is_node_critical
        }
    
    return all_metrics

# =================================
# STATE MANAGEMENT
# =================================

class DashboardState:
    def __init__(self):
        self.view = "cluster"
        self.selected_node = None
        self.selected_job = None
        self.metrics_history = {}
        self.all_metrics = {}
        self.auto_refresh = False
        self.refresh_interval = 5
        self.last_refresh = datetime.now()
    
    def update_metrics(self):
        # Get fresh metrics
        self.all_metrics = get_all_nodes_metrics()
        
        # Update metrics history
        timestamp = datetime.now()
        
        for node_name, node_data in self.all_metrics.items():
            if node_data["healthy"]:
                if node_name not in self.metrics_history:
                    self.metrics_history[node_name] = []
                
                metrics = node_data["metrics"]
                
                # Calculate totals
                cpu_total = sum(metrics.get("cpu", {}).values())
                memory_total = sum(metrics.get("memory", {}).values())
                disk_total = sum(metrics.get("disk", {}).values())
                
                history_entry = {
                    "timestamp": timestamp,
                    "cpu_total": cpu_total,
                    "memory_total": memory_total,
                    "disk_total": disk_total
                }
                
                self.metrics_history[node_name].append(history_entry)
                
                # Keep only last 100 entries to avoid memory issues
                if len(self.metrics_history[node_name]) > 100:
                    self.metrics_history[node_name].pop(0)
        
        self.last_refresh = datetime.now()
    
    def navigate_to_cluster(self):
        self.view = "cluster"
        self.selected_node = None
        self.selected_job = None
    
    def navigate_to_node(self, node_name):
        self.view = "node"
        self.selected_node = node_name
        self.selected_job = None
    
    def navigate_to_job(self, node_name, job_name):
        self.view = "job"
        self.selected_node = node_name
        self.selected_job = job_name
    
    def maybe_auto_refresh(self):
        if self.auto_refresh:
            time_since_refresh = (datetime.now() - self.last_refresh).total_seconds()
            if time_since_refresh >= self.refresh_interval:
                self.update_metrics()
                return True
        return False

# Initialize the state
if 'dashboard_state' not in st.session_state:
    st.session_state.dashboard_state = DashboardState()

# Get state object for convenience
state = st.session_state.dashboard_state

# Update metrics if needed
if not state.all_metrics:
    state.update_metrics()

# Auto-refresh check
state.maybe_auto_refresh()

# =================================
# COMPONENT VIEWS
# =================================

def render_sidebar():
    st.sidebar.header("Dashboard Controls")
    
    # Auto-refresh toggle
    auto_refresh = st.sidebar.checkbox("Auto Refresh", value=state.auto_refresh)
    refresh_interval = st.sidebar.slider("Refresh Interval (seconds)", 1, 30, state.refresh_interval)
    
    # Update state
    state.auto_refresh = auto_refresh
    state.refresh_interval = refresh_interval
    
    # Manual refresh button
    if st.sidebar.button("Refresh Now"):
        state.update_metrics()
    
    # Auto-refresh countdown
    if state.auto_refresh:
        time_since_refresh = (datetime.now() - state.last_refresh).total_seconds()
        time_remaining = max(0, state.refresh_interval - time_since_refresh)
        st.sidebar.write(f"Next refresh in: {time_remaining:.1f} seconds")
    
    # Display last refresh time
    st.sidebar.markdown("---")
    st.sidebar.write(f"Last refreshed: {state.last_refresh.strftime('%H:%M:%S')}")
    st.sidebar.write(f"Dashboard version: 2.0.0")
    
    # Add navigation shortcuts
    st.sidebar.markdown("---")
    st.sidebar.subheader("Navigation")
    if st.sidebar.button("Cluster Overview"):
        state.navigate_to_cluster()
        st.rerun()
    
    if state.view != "cluster":
        if st.sidebar.button(f"Back to Cluster"):
            state.navigate_to_cluster()
            st.rerun()
    
    if state.view == "job" and state.selected_node:
        if st.sidebar.button(f"Back to {state.selected_node}"):
            state.navigate_to_node(state.selected_node)
            st.rerun()

def render_cluster_view():
    st.header("Cluster Health")
    
    # Calculate number of columns based on number of nodes
    num_nodes = len(NODES)
    nodes_per_row = 4  # Show 4 nodes per row
    
    # Create rows based on number of nodes
    for i in range(0, num_nodes, nodes_per_row):
        cols = st.columns(min(nodes_per_row, num_nodes - i))
        
        for j, node_name in enumerate(list(NODES.keys())[i:i+nodes_per_row]):
            if j < len(cols):  # Ensure we don't exceed the number of columns
                with cols[j]:
                    # Get node status directly from all_metrics
                    is_healthy = state.all_metrics[node_name]["healthy"]
                    has_critical = state.all_metrics[node_name].get("has_critical", False)
                    has_warning = state.all_metrics[node_name].get("has_warning", False)
                    
                    # Set status text based on health and resource status
                    if not is_healthy:
                        status_text = "Unhealthy"
                        health_color = "red"
                    elif has_critical:
                        status_text = "Resource Critical"
                        health_color = "red"
                    elif has_warning:
                        status_text = "Resource Warning" 
                        health_color = "orange"
                    else:
                        status_text = "Healthy"
                        health_color = "green"
                    
                    # Set node card class
                    node_card_class = ""
                    if not is_healthy:
                        node_card_class = "overloaded"
                    elif has_critical:
                        node_card_class = "overloaded"
                    elif has_warning:
                        node_card_class = "warning"
                    
                    # Generate resource summary for nodes with issues
                    resource_summary = ""
                    if is_healthy and (has_critical or has_warning):
                        metrics = state.all_metrics[node_name]["metrics"]
                        resource_summary = "<p><strong>Resource Status:</strong></p><ul style='margin: 0; padding-left: 20px;'>"
                        
                        # Check each job for resource issues
                        cpu_critical = 0
                        cpu_warning = 0
                        memory_critical = 0
                        memory_warning = 0
                        disk_critical = 0
                        disk_warning = 0
                        
                        for job_name in metrics.get("jobs", {}):
                            # CPU check
                            if job_name in metrics.get("cpu_allocated", {}) and job_name in metrics.get("cpu", {}):
                                cpu_usage = metrics["cpu"][job_name]
                                cpu_allocated = metrics["cpu_allocated"][job_name]
                                cpu_percentage = (cpu_usage / cpu_allocated * 100) if cpu_allocated > 0 else 0
                                if cpu_percentage >= 75:
                                    cpu_critical += 1
                                elif cpu_percentage >= 65:
                                    cpu_warning += 1
                            
                            # Memory check
                            if job_name in metrics.get("memory_allocated", {}) and job_name in metrics.get("memory", {}):
                                memory_usage = metrics["memory"][job_name]
                                memory_allocated = metrics["memory_allocated"][job_name]
                                memory_percentage = (memory_usage / memory_allocated * 100) if memory_allocated > 0 else 0
                                if memory_percentage >= 75:
                                    memory_critical += 1
                                elif memory_percentage >= 65:
                                    memory_warning += 1
                            
                            # Disk check
                            if job_name in metrics.get("disk_allocated", {}) and job_name in metrics.get("disk", {}):
                                disk_usage = metrics["disk"][job_name]
                                disk_allocated = metrics["disk_allocated"][job_name]
                                disk_percentage = (disk_usage / disk_allocated * 100) if disk_allocated > 0 else 0
                                if disk_percentage >= 75:
                                    disk_critical += 1
                                elif disk_percentage >= 65:
                                    disk_warning += 1
                        
                        # Add resource summary details
                        if cpu_critical > 0:
                            resource_summary += f"<li><span style='color: red;'>CPU Critical: {cpu_critical} jobs</span></li>"
                        elif cpu_warning > 0:
                            resource_summary += f"<li><span style='color: orange;'>CPU Warning: {cpu_warning} jobs</span></li>"
                        
                        if memory_critical > 0:
                            resource_summary += f"<li><span style='color: red;'>Memory Critical: {memory_critical} jobs</span></li>"
                        elif memory_warning > 0:
                            resource_summary += f"<li><span style='color: orange;'>Memory Warning: {memory_warning} jobs</span></li>"
                        
                        if disk_critical > 0:
                            resource_summary += f"<li><span style='color: red;'>Disk Critical: {disk_critical} jobs</span></li>"
                        elif disk_warning > 0:
                            resource_summary += f"<li><span style='color: orange;'>Disk Warning: {disk_warning} jobs</span></li>"
                        
                        resource_summary += "</ul>"
                    
                    # Create node card with status
                    st.markdown(f"""
                    <div class="node-card {node_card_class}">
                        <h3>{node_name}</h3>
                        <p style="color: {health_color}; font-weight: bold;">{status_text}</p>
                        <p>Endpoint: {NODES[node_name]}</p>
                        {resource_summary}
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Direct button that sets state and triggers rerun
                    if st.button(f"Select {node_name}", key=f"select_{node_name}", use_container_width=True):
                        state.navigate_to_node(node_name)
                        st.rerun()
    
    # Display aggregate metrics
    st.header("Cluster Resource Usage")
    
    # Create a DataFrame for the metrics
    metrics_df = []
    for node_name, node_data in state.all_metrics.items():
        if node_data["healthy"]:
            metrics = node_data["metrics"]
            cpu_total = sum(metrics.get("cpu", {}).values())
            memory_total = sum(metrics.get("memory", {}).values())
            disk_total = sum(metrics.get("disk", {}).values())
            
            metrics_df.append({
                "Node": node_name,
                "CPU Usage (%)": cpu_total,
                "Memory Usage (MB)": memory_total,
                "Disk Usage (GB)": disk_total,
                "Running Jobs": len(metrics.get("jobs", {}))
            })
    
    if metrics_df:
        # Display as a table
        st.dataframe(pd.DataFrame(metrics_df), use_container_width=True)
        
        # Create a chart for resource usage
        chart_data = pd.DataFrame(metrics_df)
        
        # CPU Chart
        cpu_chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X('Node:N', title='Node'),
            y=alt.Y('CPU Usage (%):Q', title='CPU Usage (%)'),
            color=alt.Color('Node:N', legend=None)
        ).properties(
            title='CPU Usage by Node',
            height=200
        )
        
        # Memory Chart
        memory_chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X('Node:N', title='Node'),
            y=alt.Y('Memory Usage (MB):Q', title='Memory Usage (MB)'),
            color=alt.Color('Node:N', legend=None)
        ).properties(
            title='Memory Usage by Node',
            height=200
        )
        
        # Disk Chart
        disk_chart = alt.Chart(chart_data).mark_bar().encode(
            x=alt.X('Node:N', title='Node'),
            y=alt.Y('Disk Usage (GB):Q', title='Disk Usage (GB)'),
            color=alt.Color('Node:N', legend=None)
        ).properties(
            title='Disk Usage by Node',
            height=200
        )
        
        # Display charts side by side
        col1, col2, col3 = st.columns(3)
        with col1:
            st.altair_chart(cpu_chart, use_container_width=True)
        with col2:
            st.altair_chart(memory_chart, use_container_width=True)
        with col3:
            st.altair_chart(disk_chart, use_container_width=True)
    else:
        st.info("No metrics data available yet. Please refresh or check node health.")

def render_node_view():
    node_name = state.selected_node
    
    # Add back button
    if st.button("← Back to Cluster View", key="back_to_cluster", use_container_width=False):
        state.navigate_to_cluster()
        st.rerun()
    
    st.header(f"{node_name} Details")
    
    if state.all_metrics[node_name]["healthy"]:
        metrics = state.all_metrics[node_name]["metrics"]
        
        # Get node status
        has_critical = state.all_metrics[node_name].get("has_critical", False)
        has_warning = state.all_metrics[node_name].get("has_warning", False)
        
        # Set node status
        if has_critical:
            st.markdown("""
            <div class="critical">
                <h3>⚠️ Alert: Critical Resource Usage Detected</h3>
                <p>One or more jobs on this node are using more than 75% of their allocated resources.</p>
            </div>
            """, unsafe_allow_html=True)
        elif has_warning:
            st.markdown("""
            <div class="warning">
                <h3>⚠️ Warning: High Resource Usage Detected</h3>
                <p>One or more jobs on this node are using more than 65% of their allocated resources.</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Display jobs running on the node as boxes
        st.subheader("Running Jobs")
        jobs_data = metrics.get("jobs", {})
        
        if jobs_data:
            # Show jobs in a grid (4 jobs per row)
            num_jobs = len(jobs_data)
            jobs_per_row = 4
            
            # Create rows based on number of jobs
            job_items = list(jobs_data.items())
            for i in range(0, num_jobs, jobs_per_row):
                job_cols = st.columns(min(jobs_per_row, num_jobs - i))
                
                for j, (job_name, job_type) in enumerate(job_items[i:i+jobs_per_row]):
                    if j < len(job_cols):  # Ensure we don't exceed the number of columns
                        with job_cols[j]:
                            # Get resource usage for preview
                            cpu_usage = metrics.get("cpu", {}).get(job_name, 0)
                            memory_usage = metrics.get("memory", {}).get(job_name, 0)
                            disk_usage = metrics.get("disk", {}).get(job_name, 0)
                            cpu_allocated = metrics.get("cpu_allocated", {}).get(job_name, 100)  # Default to 100% if not set
                            memory_allocated = metrics.get("memory_allocated", {}).get(job_name, 1000)  # Default to 1GB if not set
                            disk_allocated = metrics.get("disk_allocated", {}).get(job_name, 10)  # Default to 10GB if not set
                            
                            # Calculate usage percentages
                            cpu_percentage = (cpu_usage / cpu_allocated * 100) if cpu_allocated > 0 else 0
                            memory_percentage = (memory_usage / memory_allocated * 100) if memory_allocated > 0 else 0
                            disk_percentage = (disk_usage / disk_allocated * 100) if disk_allocated > 0 else 0
                            
                            # Check each resource percentage for status
                            cpu_class = ""
                            memory_class = ""
                            disk_class = ""
                            
                            # Add warning icon indicators
                            cpu_indicator = ""
                            memory_indicator = ""
                            disk_indicator = ""
                            
                            if cpu_percentage >= 75:
                                cpu_class = "resource-critical"
                                cpu_indicator = "⚠️ "
                            elif cpu_percentage >= 65:
                                cpu_class = "resource-warning"
                                cpu_indicator = "⚠️ "
                                
                            if memory_percentage >= 75:
                                memory_class = "resource-critical"
                                memory_indicator = "⚠️ "
                            elif memory_percentage >= 65:
                                memory_class = "resource-warning"
                                memory_indicator = "⚠️ "
                                
                            if disk_percentage >= 75:
                                disk_class = "resource-critical"
                                disk_indicator = "⚠️ "
                            elif disk_percentage >= 65:
                                disk_class = "resource-warning"
                                disk_indicator = "⚠️ "
                            
                            # Generate job card HTML with resource-specific coloring
                            job_card = f"""
                            <div class="job-card">
                                <h3 style="color: #0066cc; margin-bottom: 10px;">{job_name}</h3>
                                <p><strong>Type:</strong> {job_type}</p>
                                <p class="{cpu_class}"><strong>CPU:</strong> {cpu_indicator}{cpu_usage:.1f}/{cpu_allocated:.1f} ({cpu_percentage:.1f}%)</p>
                                <p class="{memory_class}"><strong>Memory:</strong> {memory_indicator}{memory_usage:.1f}/{memory_allocated:.1f} MB ({memory_percentage:.1f}%)</p>
                                <p class="{disk_class}"><strong>Disk:</strong> {disk_indicator}{disk_usage:.1f}/{disk_allocated:.1f} GB ({disk_percentage:.1f}%)</p>
                            </div>
                            """
                            st.markdown(job_card, unsafe_allow_html=True)
                            
                            # Direct button that sets state and triggers rerun
                            if st.button(f"View {job_name}", key=f"job_{job_name}", use_container_width=True):
                                state.navigate_to_job(node_name, job_name)
                                st.rerun()

            # Add a summary of resource alerts for this node
            node_status = check_node_status(metrics)
            
            if node_status["has_critical"] or node_status["has_warning"]:
                alert_type = "critical" if node_status["has_critical"] else "warning"
                alert_title = "⚠️ Alert: Overloaded Resources Detected" if node_status["has_critical"] else "⚠️ Warning: Resources Approaching Threshold"
                
                resource_details = "<ul>"
                if node_status["resources"]["cpu"]["critical"] > 0:
                    resource_details += f"<li><strong>CPU Critical:</strong> {node_status['resources']['cpu']['critical']} jobs exceeding 75% utilization</li>"
                elif node_status["resources"]["cpu"]["warning"] > 0:
                    resource_details += f"<li><strong>CPU Warning:</strong> {node_status['resources']['cpu']['warning']} jobs exceeding 65% utilization</li>"
                
                if node_status["resources"]["memory"]["critical"] > 0:
                    resource_details += f"<li><strong>Memory Critical:</strong> {node_status['resources']['memory']['critical']} jobs exceeding 75% utilization</li>"
                elif node_status["resources"]["memory"]["warning"] > 0:
                    resource_details += f"<li><strong>Memory Warning:</strong> {node_status['resources']['memory']['warning']} jobs exceeding 65% utilization</li>"
                
                if node_status["resources"]["disk"]["critical"] > 0:
                    resource_details += f"<li><strong>Disk Critical:</strong> {node_status['resources']['disk']['critical']} jobs exceeding 75% utilization</li>"
                elif node_status["resources"]["disk"]["warning"] > 0:
                    resource_details += f"<li><strong>Disk Warning:</strong> {node_status['resources']['disk']['warning']} jobs exceeding 65% utilization</li>"
                resource_details += "</ul>"
                
                st.markdown(f"""
                <div class="{alert_type}">
                    <h3>{alert_title}</h3>
                    {resource_details}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info(f"No jobs running on {node_name}.")
        
        # Display historical metrics for this node
        st.subheader("Resource Usage Over Time")
        
        if node_name in state.metrics_history and state.metrics_history[node_name]:
            history_df = pd.DataFrame(state.metrics_history[node_name][-20:])  # Last 20 entries
            history_df['formatted_time'] = history_df['timestamp'].dt.strftime('%H:%M:%S')
            
            # CPU history chart
            cpu_history = alt.Chart(history_df).mark_line().encode(
                x=alt.X('formatted_time:N', title='Time', sort=None),
                y=alt.Y('cpu_total:Q', title='CPU Usage (%)'),
                tooltip=['formatted_time', 'cpu_total']
            ).properties(
                title='CPU Usage History',
                height=200
            )
            
            # Memory history chart
            memory_history = alt.Chart(history_df).mark_line().encode(
                x=alt.X('formatted_time:N', title='Time', sort=None),
                y=alt.Y('memory_total:Q', title='Memory Usage (MB)'),
                tooltip=['formatted_time', 'memory_total']
            ).properties(
                title='Memory Usage History',
                height=200
            )
            
            # Disk history chart
            disk_history = alt.Chart(history_df).mark_line().encode(
                x=alt.X('formatted_time:N', title='Time', sort=None),
                y=alt.Y('disk_total:Q', title='Disk Usage (GB)'),
                tooltip=['formatted_time', 'disk_total']
            ).properties(
                title='Disk Usage History',
                height=200
            )
            
            col1, col2 = st.columns(2)
            with col1:
                st.altair_chart(cpu_history, use_container_width=True)
                st.altair_chart(disk_history, use_container_width=True)
            with col2:
                st.altair_chart(memory_history, use_container_width=True)
        else:
            st.info("No historical data available yet. Wait for a few refresh cycles.")
    else:
        st.error(f"{node_name} is currently unhealthy or unavailable.")

def render_job_view():
    node_name = state.selected_node
    job_name = state.selected_job
    
    # Add back buttons
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("← Back to Cluster View", key="back_to_cluster_from_job"):
            state.navigate_to_cluster()
            st.rerun()
    with col2:
        if st.button(f"← Back to {node_name}", key="back_to_node"):
            state.navigate_to_node(node_name)
            st.rerun()
    
    st.header(f"Job Details: {job_name}")
    
    if state.all_metrics[node_name]["healthy"]:
        metrics = state.all_metrics[node_name]["metrics"]
        jobs_data = metrics.get("jobs", {})
        
        if job_name in jobs_data:
            job_type = jobs_data[job_name]
            
            # Get resource usage for this job
            cpu_usage = metrics.get("cpu", {}).get(job_name, 0)
            memory_usage = metrics.get("memory", {}).get(job_name, 0)
            cpu_allocated = metrics.get("cpu_allocated", {}).get(job_name, 100)
            memory_allocated = metrics.get("memory_allocated", {}).get(job_name, 1000)
            disk_allocated = metrics.get("disk_allocated", {}).get(job_name, 10)
            disk_usage = metrics.get("disk", {}).get(job_name, 0)
            
            # Calculate usage percentages
            cpu_percentage = (cpu_usage / cpu_allocated * 100) if cpu_allocated > 0 else 0
            memory_percentage = (memory_usage / memory_allocated * 100) if memory_allocated > 0 else 0
            disk_percentage = (disk_usage / disk_allocated * 100) if disk_allocated > 0 else 0
            
            # Determine if any resources are critical or warning
            has_critical = cpu_percentage >= 75 or memory_percentage >= 75 or disk_percentage >= 75
            has_warning = (not has_critical) and ((cpu_percentage >= 65) or (memory_percentage >= 65) or (disk_percentage >= 65))
            
            # Create job info card with proper status
            job_status_text = "Resource Critical" if has_critical else "Resource Warning" if has_warning else "Healthy"
            status_color = "red" if has_critical else "orange" if has_warning else "green"
            status_text_color = "white" if has_critical else status_color
            
            st.markdown(f"""
            <div class="job-card">
                <h3>{job_name}</h3>
                <p><strong>Type:</strong> {job_type}</p>
                <p><strong>Node:</strong> {node_name}</p>
                <p><strong>Status:</strong> <span style="color: {status_color}; font-weight: bold;">{job_status_text}</span></p>
            </div>
            """, unsafe_allow_html=True)
            
            # Display resource warning/critical alert if needed
            if has_critical or has_warning:
                alert_type = "critical" if has_critical else "warning"
                alert_title = "⚠️ Alert: Resource Overload Detected" if has_critical else "⚠️ Warning: Resources Approaching Threshold"
                
                resource_details = "<ul>"
                if cpu_percentage >= 75:
                    resource_details += f"<li><strong>CPU Critical:</strong> {cpu_percentage:.1f}% usage exceeding 75% of allocation</li>"
                elif cpu_percentage >= 65:
                    resource_details += f"<li><strong>CPU Warning:</strong> {cpu_percentage:.1f}% usage exceeding 65% of allocation</li>"
                
                if memory_percentage >= 75:
                    resource_details += f"<li><strong>Memory Critical:</strong> {memory_percentage:.1f}% usage exceeding 75% of allocation</li>"
                elif memory_percentage >= 65:
                    resource_details += f"<li><strong>Memory Warning:</strong> {memory_percentage:.1f}% usage exceeding 65% of allocation</li>"
                
                if disk_percentage >= 75:
                    resource_details += f"<li><strong>Disk Critical:</strong> {disk_percentage:.1f}% usage exceeding 75% of allocation</li>"
                elif disk_percentage >= 65:
                    resource_details += f"<li><strong>Disk Warning:</strong> {disk_percentage:.1f}% usage exceeding 65% of allocation</li>"
                resource_details += "</ul>"
                
                st.markdown(f"""
                <div class="{alert_type}">
                    <h3>{alert_title}</h3>
                    {resource_details}
                </div>
                """, unsafe_allow_html=True)
                
            # Display resource metrics using custom HTML
            st.subheader("Resource Usage")
            metrics_cols = st.columns(3)
            
            with metrics_cols[0]:
                cpu_color = "red" if cpu_percentage >= 75 else "#ffc107" if cpu_percentage >= 65 else "green"
                st.markdown(f"""
                <div>
                    <p style="margin-bottom: 0;">CPU Usage</p>
                    <h3 style="margin-top: 0;">{cpu_usage:.1f}/{cpu_allocated:.1f}</h3>
                    <p style="color: {cpu_color}; font-weight: bold;">{cpu_percentage:.1f}%</p>
                </div>
                """, unsafe_allow_html=True)
            
            with metrics_cols[1]:
                memory_color = "red" if memory_percentage >= 75 else "#ffc107" if memory_percentage >= 65 else "green"
                st.markdown(f"""
                <div>
                    <p style="margin-bottom: 0;">Memory Usage</p>
                    <h3 style="margin-top: 0;">{memory_usage:.1f}/{memory_allocated:.1f} MB</h3>
                    <p style="color: {memory_color}; font-weight: bold;">{memory_percentage:.1f}%</p>
                </div>
                """, unsafe_allow_html=True)
                
            with metrics_cols[2]:
                disk_color = "red" if disk_percentage >= 75 else "#ffc107" if disk_percentage >= 65 else "green"
                st.markdown(f"""
                <div>
                    <p style="margin-bottom: 0;">Disk Usage</p>
                    <h3 style="margin-top: 0;">{disk_usage:.1f}/{disk_allocated:.1f} GB</h3>
                    <p style="color: {disk_color}; font-weight: bold;">{disk_percentage:.1f}%</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Detailed chart for this job's resource usage (if available)
            st.subheader("Resource Usage Visualization")
            
            # Create dummy data for demonstration (real implementation would track history per job)
            if node_name in state.metrics_history and state.metrics_history[node_name]:
                # For simplicity, we'll generate sample data based on the current value
                chart_data = []
                history = state.metrics_history[node_name][-10:]  # Last 10 entries
                
                for i, entry in enumerate(history):
                    # Generate slightly varying values based on current metrics
                    cpu_var = cpu_usage * (0.9 + 0.2 * random.random())  # Vary by ±10%
                    memory_var = memory_usage * (0.9 + 0.2 * random.random())
                    disk_var = disk_usage * (0.95 + 0.1 * random.random())
                    
                    # Use actual timestamp with offset
                    time_str = (entry["timestamp"] - timedelta(minutes=i)).strftime('%H:%M:%S')
                    
                    chart_data.append({
                        "time": time_str,
                        "CPU (%)": cpu_var,
                        "Memory (MB)": memory_var,
                        "Disk (GB)": disk_var
                    })
                
                # Convert to DataFrame for charting
                df = pd.DataFrame(chart_data)
                
                # Display charts
                st.line_chart(df.set_index('time')[['CPU (%)', 'Memory (MB)']])
            else:
                st.info("No historical data available for this job yet.")
            
            # Job management options
            st.subheader("Job Management")
            action_cols = st.columns(4)
            with action_cols[0]:
                if st.button("Restart Job", key="restart_job"):
                    st.success(f"Simulated: {job_name} restart initiated")
            with action_cols[1]:
                if st.button("Stop Job", key="stop_job"):
                    st.error(f"Simulated: {job_name} stop initiated")
            with action_cols[2]:
                if st.button("View Logs", key="view_logs"):
                    st.info(f"Simulated: Fetching logs for {job_name}")
            with action_cols[3]:
                if st.button("Scale Resources", key="scale_resources"):
                    st.info(f"Simulated: Resource scaling dialog for {job_name}")
        else:
            st.error(f"Job {job_name} was not found or is no longer running.")
    else:
        st.error(f"{node_name} is currently unhealthy or unavailable.")

# =================================
# MAIN APP RENDERING
# =================================

# Main dashboard title
st.title("Node Cluster Dashboard")

# Render sidebar
render_sidebar()

# Render the appropriate view based on state
if state.view == "cluster":
    render_cluster_view()
elif state.view == "node" and state.selected_node in NODES:
    render_node_view()
elif state.view == "job" and state.selected_node in NODES and state.selected_job:
    render_job_view()
else:
    # If invalid state, reset to cluster view
    state.navigate_to_cluster()
    st.rerun()

