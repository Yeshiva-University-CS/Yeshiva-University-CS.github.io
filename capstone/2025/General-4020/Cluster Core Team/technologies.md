# Tools & Technologies

## ETCD
In order to provide all its functionality, the Cluster Core needs an underlying persistent storage system. ETCD was chosen for this purpose because it is a key value store, allowing the necessary data to be stored and retrieved quickly and efficiently. It also provides the necessary watch functionality to allow the Cluster Core to react to changes in the data. Redis was also considered for this purpose, but ETCD was chosen because it is more closely aligned with the technology stack used by Kubernetes.

## Fast API
Fast API was chosen to implement the API for the Cluster Core because it is a modern, fast (high-performance), web framework for building APIs with Python 3.6+ based on standard Python type hints. It is easy to use, easy to learn, and easy to debug. It also provides automatic interactive API documentation (Swagger UI) and validation. Flask was also considered, but Fast API was chosen because Flask is slower for high-concurrency scenarios and does not provide automatic interactive API documentation.

## Python
Python was the language of choice because of its ease-of-use when running scripts and its ability to quickly prototype and develop applications. Java was considered as well, but its lack of support for popular libraries and frameworks like Fast API made it less suitable for this project.

## Streamlit
Streamlit was chosen for implementing the dashboard because it enables rapid development of interactive data applications with pure Python. It features a reactive update system that automatically refreshes visualizations when cluster data changes, making it ideal for monitoring real-time system health. While Dash and Plotly were considered, Streamlit's minimal boilerplate code and tight integration with Python data libraries made it the superior choice for quickly building an intuitive interface to display cluster status information to users.
