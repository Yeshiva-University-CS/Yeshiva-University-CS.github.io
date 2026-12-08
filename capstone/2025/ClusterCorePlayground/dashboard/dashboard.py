import streamlit as st
import pandas as pd
#import altair as alt
from datetime import timedelta, datetime
import time
import sys
import os

# Add parent directory to path so we can import the models
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import models - with error handling
from models.resources import Resources
from models.node_usage import NodeUsage
from models.service import Service
from models.service_instance import ServiceInstance, Status
from models.service_metric import ServiceMetricV2
from models.node_metric import NodeMetricV2, NodeStatus
from models.cluster_metric import ClusterMetricV2
from MetricsDataManager import get_metrics_manager
from streamlit_modal import Modal


# Set page config with auto-refresh explicitly enabled
st.set_page_config(
    page_title="Cluster Dashboard",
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
        color: #000000;
    }
    .metric-box h3 {
        color: #000000;
    }
    .metric-box p {
        color: #000000;
    }
    
    /* Status color classes */
    .overloaded {
        border-left: 4px solid #dc3545 !important;
        background-color: #f8d7da !important;
        color: #000000 !important;
    }
    .warning {
        border-left: 4px solid #ffc107 !important;
        background-color: #fff3cd !important;
        color: #000000 !important;
    }
    .overloaded-text {
        color: #dc3545 !important;
        font-weight: bold;
    }
    .warning-text {
        color: #ff8c00 !important;
        font-weight: bold;
    }
    
    /* Card styles */
    .node-card {
        border: 1px solid #ccc;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        transition: all 0.3s ease;
        background-color: #f5f9ff;
        color: #000000;
    }
    .node-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        background-color: #e9f2ff;
    }
    .node-card.overloaded {
        border-left: 4px solid #dc3545 !important;
        background-color: #f8d7da !important;
        color: #000000;
    }
    .node-card.warning {
        border-left: 4px solid #ffc107 !important;
        background-color: #fff3cd !important;
        color: #000000;
    }
    
    /* Service card styles */
    .service-card {
        border: 1px solid #ccc;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        transition: all 0.3s ease;
        background-color: #f9f9f9;
        color: #000000;
    }
    .service-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        background-color: #f0f0f0;
    }
    .service-card.overloaded {
        border-left: 4px solid #dc3545 !important;
        background-color: #f8d7da !important;
        color: #000000;
    }
    .service-card.warning {
        border-left: 4px solid #ffc107 !important;
        background-color: #fff3cd !important;
        color: #000000;
    }
    
    /* Resource status colors - with !important for priority */
    .resource-critical {
        color: #dc3545 !important;
        font-weight: bold !important;
    }
    .resource-warning {
        color: #ffc107 !important;
        font-weight: bold !important;
    }
    .resource-critical strong {
        color: #dc3545 !important;
    }
    .resource-warning strong {
        color: #ffc107 !important;
    }
    
    /* Alert box styles */
    .warning-alert {
        color: #000000;
        background-color: #fff3cd;
        border-color: #ffeeba;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    .warning-alert h3 {
        color: #856404;
    }
    .critical-alert {
        color: #000000;
        background-color: #f8d7da;
        border-color: #f5c6cb;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    .critical-alert h3 {
        color: #721c24;
    }
</style>
""", unsafe_allow_html=True)

# =================================
# HELPER FUNCTIONS
# =================================

def check_resource_status(usage_percent):
    """Determine status based on percentage (0=OK, 1=Warning, 2=Critical)"""
    if usage_percent >= 75:
        return 2  # Critical
    elif usage_percent >= 65:
        return 1  # Warning
    return 0  # OK

def check_service_resource_status(service: ServiceMetricV2):
    """Check if a service has any resources with high usage"""
    cpu_status = check_resource_status(service.cpu_usage_percent())
    ram_status = check_resource_status(service.ram_usage_percent())
    disk_status = check_resource_status(service.disk_usage_percent())
    
    has_warning = any(status == 1 for status in [cpu_status, ram_status, disk_status])
    has_critical = any(status == 2 for status in [cpu_status, ram_status, disk_status])
    
    return {
        "has_warning": has_warning,
        "has_critical": has_critical,
        "cpu_status": cpu_status,
        "ram_status": ram_status,
        "disk_status": disk_status
    }

def check_node_resource_status(node: NodeMetricV2):
    """Check if a node has any resources with high usage or any services with high usage"""
    # First check the node's direct resource usage
    node_cpu_status = check_resource_status(node.cpu_usage_percent())
    node_ram_status = check_resource_status(node.ram_usage_percent())
    node_disk_status = check_resource_status(node.disk_usage_percent())
    
    node_direct_warning = any(status == 1 for status in [node_cpu_status, node_ram_status, node_disk_status])
    node_direct_critical = any(status == 2 for status in [node_cpu_status, node_ram_status, node_disk_status])
    
    # Then check if any services have high usage
    services_with_warning = 0
    services_with_critical = 0
    
    for service in node.get_services.values():
        service_status = check_service_resource_status(service)
        if service_status["has_critical"]:
            services_with_critical += 1
        elif service_status["has_warning"]:
            services_with_warning += 1
    
    return {
        "has_warning": node_direct_warning or services_with_warning > 0,
        "has_critical": node_direct_critical or services_with_critical > 0,
        "cpu_status": node_cpu_status,
        "ram_status": node_ram_status,
        "disk_status": node_disk_status,
        "services_with_warning": services_with_warning,
        "services_with_critical": services_with_critical
    }

# =================================
# STATE MANAGEMENT
# =================================

# Initialize the singleton metrics data manager with error handling
try:
    # Try to get the metrics manager
    etcd_host = os.environ.get('ETCD_HOST', 'localhost')
    etcd_port = int(os.environ.get('ETCD_PORT', 2379))
    data_manager = get_metrics_manager(etcd_host, etcd_port)
    
    # Set the refresh interval to 2 seconds
    data_manager.set_refresh_interval(2)
    
    # Force an initial refresh to ensure we have data
    #data_manager.force_refresh()

    # Start auto-refresh in the background if not already started
    if not hasattr(st.session_state, 'auto_refresh_started'):
        data_manager.start_auto_refresh()
        st.session_state.auto_refresh_started = True
        data_manager.force_refresh()
except Exception as e:
    st.error(f"Failed to initialize metrics manager: {str(e)}")
    import traceback
    st.error(traceback.format_exc())
    # Create a dummy data manager to prevent further errors
    data_manager = None

class DashboardState:
    def __init__(self):
        self.view = "cluster"  # 'cluster', 'node', or 'service'
        self.selected_node = None
        self.selected_service = None
        self.auto_rerun = True
        
    def navigate_to_cluster(self):
        """Navigate to cluster view"""
        self.view = "cluster"
        self.selected_node = None
        self.selected_service = None
    
    def navigate_to_node(self, node_id: str):
        """Navigate to node view"""
        self.view = "node"
        self.selected_node = node_id
        self.selected_service = None
    
    def navigate_to_service(self, node_id: str, service_name: str):
        """Navigate to service view"""
        self.view = "service"
        self.selected_node = node_id
        self.selected_service = service_name

# Initialize state in session state
if 'dashboard_state' not in st.session_state:
    st.session_state.dashboard_state = DashboardState()

# Get state for convenience
state = st.session_state.dashboard_state

# Get the current time for auto-rerun
current_time = time.time()

# Add a special initialization check
if data_manager is None:
    # Create a dummy ClusterMetricV2 to prevent errors
    cluster_metrics = ClusterMetricV2()
    last_refresh = datetime.now()
else:
    try:
        # Always get the latest metrics from the singleton
        cluster_metrics = data_manager.get_cluster_metrics()

        # Handle the case where cluster_metrics might be None (initial loading)
        if cluster_metrics is None:
            # Force an initial refresh to get data
            data_manager.force_refresh()
            cluster_metrics = data_manager.get_cluster_metrics()
            
            # If still None, create a default empty ClusterMetricV2 instance
            if cluster_metrics is None:
                cluster_metrics = ClusterMetricV2()
                st.warning("Unable to retrieve cluster data. Using empty dataset.")

        # Get the last refresh time
        last_refresh = datetime.fromtimestamp(data_manager.get_last_refresh_time())
    except Exception as e:
        st.error(f"Error retrieving cluster metrics: {str(e)}")
        # Create a default empty ClusterMetricV2 instance
        cluster_metrics = ClusterMetricV2()
        last_refresh = datetime.now()

# =================================
# CLUSTER VIEW
# =================================

def render_cluster_view():
    st.title("Cluster Dashboard")
    
    cluster_metrics = data_manager.get_cluster_metrics()
    
    # Display cluster-wide metrics at the top
    try:
        cluster_cpu_percent = cluster_metrics.cpu_usage_percent()
        cluster_ram_percent = cluster_metrics.ram_usage_percent()
        cluster_disk_percent = cluster_metrics.disk_usage_percent()
    except Exception as e:
        st.error(f"Error calculating cluster metrics: {str(e)}")
        if st.button("Retry"):
            data_manager.force_refresh()
            st.rerun()
        return
    
    # Determine colors based on usage percentages
    cpu_color = "red" if cluster_cpu_percent >= 75 else "orange" if cluster_cpu_percent >= 65 else "green"
    ram_color = "red" if cluster_ram_percent >= 75 else "orange" if cluster_ram_percent >= 65 else "green"
    disk_color = "red" if cluster_disk_percent >= 75 else "orange" if cluster_disk_percent >= 65 else "green"
    
    st.header("Cluster Health")
    
    # Display cluster metrics
    cols = st.columns(3)
    with cols[0]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>Cluster CPU</h3>
            <p style="color: {cpu_color}; font-weight: bold;">{cluster_cpu_percent:.1f}%</p>
            <p>{cluster_metrics.total_cpu_usage()}/{cluster_metrics.total_cpu_capacity()} cores</p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[1]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>Cluster RAM</h3>
            <p style="color: {ram_color}; font-weight: bold;">{cluster_ram_percent:.1f}%</p>
            <p>{cluster_metrics.total_ram_usage():.1f}/{cluster_metrics.total_ram_capacity():.1f} GB</p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[2]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>Cluster Disk</h3>
            <p style="color: {disk_color}; font-weight: bold;">{cluster_disk_percent:.1f}%</p>
            <p>{cluster_metrics.total_disk_usage():.1f}/{cluster_metrics.total_disk_capacity():.1f} GB</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Display nodes
    st.header("Nodes")
    
    # Calculate number of columns based on number of nodes
    num_nodes = len(cluster_metrics.nodes)
    nodes_per_row = 3  # Show 3 nodes per row
    
    # Create rows based on number of nodes
    for i in range(0, num_nodes, nodes_per_row):
        cols = st.columns(min(nodes_per_row, num_nodes - i))
        
        node_ids = list(cluster_metrics.nodes.keys())
        for j in range(min(nodes_per_row, num_nodes - i)):
            node_id = node_ids[i + j]
            with cols[j]:
                node = cluster_metrics.nodes[node_id]
                
                # Check if node is online and resource status
                # Updated: Changed to check for HEALTHY vs DISCONNECTED
                is_online = node.get_status == NodeStatus.HEALTHY
                
                if is_online:
                    # Check resource status
                    resource_status = check_node_resource_status(node)
                    has_critical = resource_status["has_critical"]
                    has_warning = resource_status["has_warning"]
                    
                    # Set node card status
                    if has_critical:
                        status_text = "Resource Critical"
                        node_card_class = "overloaded"
                        health_color = "red"
                    elif has_warning:
                        status_text = "Resource Warning"
                        node_card_class = "warning"
                        health_color = "orange"
                    else:
                        status_text = "Healthy"
                        node_card_class = ""
                        health_color = "green"
                else:
                    status_text = "Offline"
                    node_card_class = "overloaded"
                    health_color = "red"
                
                # Generate resource details if needed
                resource_details = ""
                if is_online:
                    cpu_status = resource_status["cpu_status"]
                    ram_status = resource_status["ram_status"]
                    disk_status = resource_status["disk_status"]
                    
                    # Only add details if there's at least one warning/critical
                    if cpu_status != 0 or ram_status != 0 or disk_status != 0:
                        resource_details = "<p style='color: #000000;'><strong style='color: #000000;'>Resource Status:</strong></p><ul style='margin: 0; padding-left: 20px;'>"
                        
                        if cpu_status == 2:
                            resource_details += f"<li><span style='color: red;'>CPU Critical: {node.cpu_usage_percent():.1f}%</span></li>"
                        elif cpu_status == 1:
                            resource_details += f"<li><span style='color: orange;'>CPU Warning: {node.cpu_usage_percent():.1f}%</span></li>"
                        
                        if ram_status == 2:
                            resource_details += f"<li><span style='color: red;'>RAM Critical: {node.ram_usage_percent():.1f}%</span></li>"
                        elif ram_status == 1:
                            resource_details += f"<li><span style='color: orange;'>RAM Warning: {node.ram_usage_percent():.1f}%</span></li>"
                        
                        if disk_status == 2:
                            resource_details += f"<li><span style='color: red;'>Disk Critical: {node.disk_usage_percent():.1f}%</span></li>"
                        elif disk_status == 1:
                            resource_details += f"<li><span style='color: orange;'>Disk Warning: {node.disk_usage_percent():.1f}%</span></li>"
                        
                        resource_details += "</ul>"
                
                # Get timestamp representation
                # Updated: Use the get_heartbeat_timestamp property directly
                heartbeat_time = datetime.fromtimestamp(node.get_heartbeat_timestamp / 1000).strftime('%H:%M:%S') if node.get_heartbeat_timestamp > 0 else 'N/A'
                
                # Create node card
                st.markdown(f"""
                <div class="node-card {node_card_class}">
                    <h3 style="color: #000000;">{node.get_node_id}</h3>
                    <p style="color: {health_color}; font-weight: bold;">{status_text}</p>
                    <p style="color: #000000;">Last heartbeat: {heartbeat_time}</p>
                    <p style="color: #000000;">Services: {len(node.get_services) if is_online else 'N/A'}</p>
                    {resource_details}
                </div>
                """, unsafe_allow_html=True)
                
                # Button to view node details
                if is_online:
                    if st.button(f"View {node.get_node_id}", key=f"view_{node.get_node_id}"):
                        state.navigate_to_node(node.get_node_id)
                        st.rerun()
    
    # Display resource usage metrics as a table
    st.header("Resource Usage Details")
    
    # Create a DataFrame for the metrics
    metrics_df = []
    for node_id, node in cluster_metrics.nodes.items():
        if node.get_status == NodeStatus.HEALTHY:
            metrics_df.append({
                "Node": node.get_node_id,
                "CPU Usage (%)": f"{node.cpu_usage_percent():.1f}%",
                "CPU Usage": f"{node.get_resource_usage.get_cpu}/{node.get_total_specs.get_cpu}",
                "RAM Usage (%)": f"{node.ram_usage_percent():.1f}%",
                "RAM Usage (GB)": f"{node.get_resource_usage.get_ram:.1f}/{node.get_total_specs.get_ram:.1f}",
                "Disk Usage (%)": f"{node.disk_usage_percent():.1f}%",
                "Disk Usage (GB)": f"{node.get_resource_usage.get_disk:.1f}/{node.get_total_specs.get_disk:.1f}",
                "Running Services": len(node.get_services)
            })
    
    if metrics_df:
        st.dataframe(pd.DataFrame(metrics_df), use_container_width=True)
    else:
        st.info("No online nodes found")
    
    # Add a manual refresh button
    if st.button("Manual Refresh", key="refresh_cluster"):
        data_manager.force_refresh()
        st.rerun()

    if state.auto_rerun:
        time.sleep(1)
        st.rerun()

def render_node_view():
    node_id = state.selected_node
    #node = cluster_metrics.get_node(node_id)
    node = data_manager.get_node_information(node_id)
    
    if not node or node.get_status != NodeStatus.HEALTHY:
        st.error(f"Node {node_id} is not available or offline")
        if st.button("Back to Cluster View"):
            state.navigate_to_cluster()
            st.rerun()
        return
    
    # Navigation
    if st.button("← Back to Cluster View", key="back_to_cluster"):
        state.navigate_to_cluster()
        st.rerun()
    
    st.title(f"Node: {node.get_node_id}")
    
    # Display last refresh time
    #st.write(f"Last refreshed: {state.last_node_refresh.strftime('%H:%M:%S')} (Auto-refresh: {'On' if state.auto_refresh else 'Off'})")
    
    # Display node metrics
    node_cpu_percent = node.cpu_usage_percent()
    node_ram_percent = node.ram_usage_percent()
    node_disk_percent = node.disk_usage_percent()
    
    # Determine colors based on usage percentages
    cpu_color = "red" if node_cpu_percent >= 75 else "orange" if node_cpu_percent >= 65 else "green"
    ram_color = "red" if node_ram_percent >= 75 else "orange" if node_ram_percent >= 65 else "green"
    disk_color = "red" if node_disk_percent >= 75 else "orange" if node_disk_percent >= 65 else "green"
    
    # Display node overview
    st.header("Node Health")
    
    # Display node metrics in boxes
    cols = st.columns(3)
    with cols[0]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>CPU Usage</h3>
            <p style="color: {cpu_color}; font-weight: bold;">{node_cpu_percent:.1f}%</p>
            <p>{node.get_resource_usage.get_cpu}/{node.get_total_specs.get_cpu} cores</p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[1]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>RAM Usage</h3>
            <p style="color: {ram_color}; font-weight: bold;">{node_ram_percent:.1f}%</p>
            <p>{node.get_resource_usage.get_ram:.1f}/{node.get_total_specs.get_ram:.1f} MB</p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[2]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>Disk Usage</h3>
            <p style="color: {disk_color}; font-weight: bold;">{node_disk_percent:.1f}%</p>
            <p>{node.get_resource_usage.get_disk:.1f}/{node.get_total_specs.get_disk:.1f} MB</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Check for resource warnings/critical alerts
    resource_status = check_node_resource_status(node)
    if resource_status["has_critical"]:
        st.markdown("""
        <div class="critical-alert">
            <h3>⚠️ Critical Resource Usage</h3>
            <p>This node has one or more service_instances with critically high usage (>75%).</p>
        </div>
        """, unsafe_allow_html=True)
    elif resource_status["has_warning"]:
        st.markdown("""
        <div class="warning-alert">
            <h3>⚠️ Warning: High Resource Usage</h3>
            <p>This node has one or more service_instances with high usage (>65%).</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Services running on this node
    st.header("Services")
    
    if not node.get_services:
        st.info(f"No services running on {node.get_node_id}")
    else:
        # Convert dictionary to list for grid display
        service_list = list(node.get_services.values())
        num_services = len(service_list)
        services_per_row = 3
        
        for i in range(0, num_services, services_per_row):
            cols = st.columns(min(services_per_row, num_services - i))
            
            for j in range(min(services_per_row, num_services - i)):
                if i + j < num_services:
                    with cols[j]:
                        service = service_list[i + j]
                        
                        # Check service resource status
                        service_status = check_service_resource_status(service)
                        has_critical = service_status["has_critical"]
                        has_warning = service_status["has_warning"]
                        
                        # Determine card class based on status
                        if has_critical:
                            card_class = "overloaded"
                            status_color = "red"
                        elif has_warning:
                            card_class = "warning"
                            status_color = "orange"
                        else:
                            card_class = ""
                            status_color = "green"
                        
                        # Determine resource status classes and indicators
                        cpu_class = ""
                        cpu_indicator = ""
                        if service_status["cpu_status"] == 2:
                            cpu_class = "resource-critical"
                            cpu_indicator = "⚠️ "
                        elif service_status["cpu_status"] == 1:
                            cpu_class = "resource-warning"
                            cpu_indicator = "⚠️ "
                        
                        ram_class = ""
                        ram_indicator = ""
                        if service_status["ram_status"] == 2:
                            ram_class = "resource-critical"
                            ram_indicator = "⚠️ "
                        elif service_status["ram_status"] == 1:
                            ram_class = "resource-warning"
                            ram_indicator = "⚠️ "
                        
                        disk_class = ""
                        disk_indicator = ""
                        if service_status["disk_status"] == 2:
                            disk_class = "resource-critical"
                            disk_indicator = "⚠️ "
                        elif service_status["disk_status"] == 1:
                            disk_class = "resource-warning"
                            disk_indicator = "⚠️ "
                        
                        # Create service card
                        status_text = "Healthy"
                        if has_critical:
                            status_text = "Resource Critical"
                        elif has_warning:
                            status_text = "Resource Warning"
                        
                        # Extract service name from image URL
                        image_parts = service.get_image_url.split("/")
                        service_name = image_parts[-1].split(":")[0] if len(image_parts) > 0 else "unknown"
                        
                        st.markdown(f"""
                        <div class="service-card {card_class}">
                            <h3 style="color: #000000;">{service_name}</h3>
                            <p style="color: #000000;"><strong>ID:</strong> {service.get_unique_id}</p>
                            <p style="color: {status_color}; font-weight: bold;">{status_text}</p>
                            <p class="{cpu_class}"><strong style="color: #000000;">CPU:</strong> {cpu_indicator}{service.get_resource_usage.get_cpu}</p>
                            <p class="{ram_class}"><strong style="color: #000000;">RAM:</strong> {ram_indicator}{service.get_resource_usage.get_ram}</p>
                            <p class="{disk_class}"><strong style="color: #000000;">Disk:</strong> {disk_indicator}{service.get_resource_usage.get_disk:.1f}</p>
                        </div>
                        """, unsafe_allow_html=True)

                        if st.button(f"View {service.get_unique_id}", key=f"view_service_{service.get_unique_id}"):
                            state.navigate_to_service(node.get_node_id, service.get_unique_id)
                            st.rerun()
        
        # Display service metrics as a table
        st.subheader("Service Resource Usage")
        
        service_metrics = []
        for service in node.get_services.values():  # Use .values() to iterate through services
            # Extract service name from image URL
            image_parts = service.get_image_url.split("/")
            service_name = image_parts[-1].split(":")[0] if len(image_parts) > 0 else "unknown"
            
            service_metrics.append({
                "Name": service_name,
                "ID": service.get_unique_id,
                "CPU (%)": f"{service.cpu_usage_percent():.1f}%",
                "CPU Usage": f"{service.get_resource_usage.get_cpu}/{service.get_requested_resources.get_cpu}",
                "RAM (%)": f"{service.ram_usage_percent():.1f}%",
                "RAM Usage (MB)": f"{service.get_resource_usage.get_ram}/{service.get_requested_resources.get_ram}",
                "Disk (%)": f"{service.disk_usage_percent():.1f}%",
                "Disk Usage (MB)": f"{service.get_resource_usage.get_disk:.1f}/{service.get_requested_resources.get_disk:.1f}"
            })
        
        st.dataframe(pd.DataFrame(service_metrics), use_container_width=True)
        
    # Add a manual refresh button
    if st.button("Refresh Data", key="refresh_node"):
        state.refresh_node_data()
        st.rerun()

    # Force a rerun every few seconds to check for auto-refresh
    if state.auto_rerun:
        time.sleep(1)  # Small sleep to prevent excessive CPU usage
        st.rerun()



# =================================
# SERVICE VIEW
# =================================

def render_service_view():
    node_id = state.selected_node
    service_id = state.selected_service
    
    service = data_manager.get_service_information(node_id, service_id)
    
    if not service:
        st.error(f"Service {service_id} not found or unavailable")
        st.error(f"{service}")
        if st.button("Back to Node View"):
            state.navigate_to_node(node_id)
            st.rerun()
        return
    
    # Navigation buttons
    col1, col2 = st.columns([1, 2])
    with col1:
        if st.button("← Back to Cluster", key="back_to_cluster_from_service"):
            state.navigate_to_cluster()
            st.rerun()
    with col2:
        if st.button(f"← Back to Node {node_id}", key="back_to_node_from_service"):
            state.navigate_to_node(node_id)
            st.rerun()
    
    # Extract service name from image URL
    image_parts = service.get_image_url.split("/")
    service_name = image_parts[-1].split(":")[0] if len(image_parts) > 0 else "unknown"
    
    st.title(f"Service: {service_name}")
    
    # Display service status
    status_badge = ""
    if service.get_status == Status.STARTED:
        status_badge = '<span style="background-color: #28a745; color: white; padding: 3px 8px; border-radius: 3px;">Started</span>'
    elif service.get_status == Status.START_REQUESTED:
        status_badge = '<span style="background-color: #ffc107; color: black; padding: 3px 8px; border-radius: 3px;">Start Requested</span>'
    elif service.get_status == Status.STOPPED:
        status_badge = '<span style="background-color: #6c757d; color: white; padding: 3px 8px; border-radius: 3px;">Stopped</span>'
    elif service.get_status == Status.STOP_REQUESTED:
        status_badge = '<span style="background-color: #fd7e14; color: white; padding: 3px 8px; border-radius: 3px;">Stop Requested</span>'
    elif service.get_status == Status.DEPLOYED:
        status_badge = '<span style="background-color: #17a2b8; color: white; padding: 3px 8px; border-radius: 3px;">Deployed</span>'
    elif service.get_status == Status.DEPLOYMENT_FAILED:
        status_badge = '<span style="background-color: #dc3545; color: white; padding: 3px 8px; border-radius: 3px;">Deployment Failed</span>'
    elif service.get_status == Status.DEPLOY_REQUESTED:
        status_badge = '<span style="background-color: #6610f2; color: white; padding: 3px 8px; border-radius: 3px;">Deploy Requested</span>'
    
    # Display basic service information
    st.markdown(f"**Service Name:** {service_name}")
    st.markdown(f"**Service ID:** {service.get_unique_id}")
    st.markdown(f"**Service Status:** {status_badge}", unsafe_allow_html=True)
    st.markdown(f"**Node:** {node_id}")
    st.markdown(f"**Image:** {service.get_image_url}")
    st.markdown(f"**Replicas:** {service.get_number_of_replicas}")
    
    # Calculate resource percentages - Using the CPU/RAM/disk_usage_percent methods from ServiceMetricV2
    cpu_percent = service.cpu_usage_percent()
    ram_percent = service.ram_usage_percent()
    disk_percent = service.disk_usage_percent()
    
    # Determine colors based on usage percentages
    cpu_color = "red" if cpu_percent >= 75 else "orange" if cpu_percent >= 65 else "green"
    ram_color = "red" if ram_percent >= 75 else "orange" if ram_percent >= 65 else "green"
    disk_color = "red" if disk_percent >= 75 else "orange" if disk_percent >= 65 else "green"
    
    # Resource warnings
    if cpu_percent >= 75 or ram_percent >= 75 or disk_percent >= 75:
        st.markdown("""
        <div class="critical-alert">
            <h3>⚠️ Critical Resource Usage</h3>
            <p>This service has one or more resources with critically high usage (>75%).</p>
        </div>
        """, unsafe_allow_html=True)
    elif cpu_percent >= 65 or ram_percent >= 65 or disk_percent >= 65:
        st.markdown("""
        <div class="warning-alert">
            <h3>⚠️ Warning: High Resource Usage</h3>
            <p>This service has one or more resources with high usage (>65%).</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Display resource metrics - Using Cresources format
    st.header("Resource Usage")
    
    cols = st.columns(3)
    with cols[0]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>CPU Usage</h3>
            <p style="color: {cpu_color}; font-weight: bold;">{cpu_percent:.1f}%</p>
            <p>{service.get_resource_usage.get_cpu} </p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[1]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>RAM Usage</h3>
            <p style="color: {ram_color}; font-weight: bold;">{ram_percent:.1f}%</p>
            <p>{service.get_resource_usage.get_ram} MB</p>
        </div>
        """, unsafe_allow_html=True)
    
    with cols[2]:
        st.markdown(f"""
        <div class="metric-box">
            <h3>Disk Usage</h3>
            <p style="color: {disk_color}; font-weight: bold;">{disk_percent:.1f}%</p>
            <p>{service.get_resource_usage.get_disk:.1f} GB</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Service management options - logs modal
    messages = data_manager.get_real_time_log(state.selected_service)
    
    modal = Modal("Real Time Logs", key="logs")

    if st.button("Show Logs"):
        modal.open()

    if modal.is_open():
        with modal.container():
            if not messages:
                st.write(f"Waiting for messages with header {state.selected_service}...")
            else:
                # Display all messages in reverse order (newest first)
                st.code(messages) 
            if st.button("Close"):
                modal.close()

    # Add a refresh button
    if st.button("Refresh Data", key="refresh_service"):
        time.sleep(1)  # Small sleep to prevent excessive CPU usage
        st.rerun()
    
    # Force a rerun every few seconds to check for auto-refresh
    if state.auto_rerun:
        time.sleep(2)  # Small sleep to prevent excessive CPU usage
        st.rerun()

# =================================
# MAIN APP
# =================================

# Check if data_manager initialization failed
if data_manager is None:
    st.error("Failed to initialize the metrics data manager. Please check your connection and try reloading the page.")
    if st.button("Reload Page"):
        st.rerun()
    st.stop()

# Add a title and refresh time
st.sidebar.title("Dashboard Controls")
try:
    st.sidebar.markdown(f"Last refresh: {last_refresh.strftime('%H:%M:%S')}")
except Exception as e:
    st.sidebar.markdown("Last refresh: Not available")
# Add auto-refresh control to sidebar with explanation
st.sidebar.header("Auto-Refresh Settings")
st.sidebar.info("Dashboard automatically refreshes every 1 seconds")


# Update all navigation buttons to use experimental_rerun
if st.sidebar.button("Cluster Overview"):
    state.navigate_to_cluster()
    st.rerun()

if state.view == "node" or state.view == "service":
    if st.sidebar.button("Back to Cluster"):
        state.navigate_to_cluster()
        st.rerun()

if state.view == "service":
    if st.sidebar.button(f"Back to Node {state.selected_node}"):
        state.navigate_to_node(state.selected_node)
        st.rerun()

# Add manual refresh button in sidebar
if st.sidebar.button("Manual Refresh", key="sidebar_refresh"):
    if data_manager is not None:
        data_manager.force_refresh()
    st.rerun()  # Use experimental_rerun for more reliable refresh

# Render appropriate view based on state
if state.view == "cluster":
    render_cluster_view()
elif state.view == "node":
    render_node_view()
elif state.view == "service":
    render_service_view()
else:
    # Default to cluster view if something is wrong
    state.navigate_to_cluster()
    st.rerun()
