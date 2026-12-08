import argparse
# import etcd3
from fastapi import FastAPI
from pydantic import BaseModel
import json
import requests

from models.current_usage import CurrentUsage
from models.job_deployed import JobDeployed
from models.specs import Specs
from models.resources import Resources
from storage_classes.etcd_implementation import EtcdClient

app = FastAPI()
etcd = None
CONFIG_SERVICE_IP = None

def connect_to_etcd():
    # response = requests.get(f"http://{CONFIG_SERVICE_IP}:5001/get-configuration")
    # etcd_node = response.json().get("etcd_node")
    # host, port = etcd_node.split(":")
    global etcd
    etcd = EtcdClient()
    etcd.connect(host="127.0.0.1", port=int(2379))


@app.post("/schedule-job")
def schedule_task(job: JobDeployed):
    global etcd
    if not etcd:
        connect_to_etcd()

    values = etcd.get_prefix("/workers")
    worker_names = [metadata.key.decode().split('/')[2] for _, metadata in values]

    workers = {}
    for worker in worker_names:
        total_specs_val = etcd.get(f"/workers/{worker}/specs")[0].decode()
        current_usage_val = etcd.get(f"/workers/{worker}/current_usage")
        total_specs = Specs.from_dict(json.loads(total_specs_val))
        if not current_usage_val or not current_usage_val[0]:
            usage_dict = {
                "current_usage": {
                    "cpu": 0, 
                    "ram": 0, 
                    "disk": 0
                }
            }
        else:
            usage_dict = json.loads(current_usage_val[0].decode())
        current_usage = CurrentUsage.from_dict(usage_dict)

        available_resources = Resources.from_two_specs(total_specs, current_usage)
        workers[worker] = available_resources

    selected_workers = []
    selected = 0
    job_resources = job.get_expected_usage
    for worker, available_resources in workers.items():
        if available_resources.get_cpu >= job_resources.get_cpu and available_resources.get_ram >= job_resources.get_ram and available_resources.get_disk >= job_resources.get_disk:
            selected_workers.append(worker)
            selected += 1
        if selected == job.get_number_of_replicas:
            break

    # Store task assignments in etcd
    for worker in selected_workers:
        etcd.put(f"/workers/{worker}/services_running/task1", json.dumps(job.to_json_dict()))
        etcd.put(f"/system_services/task1", "assigned")

    return {"message": f"Task task1 scheduled", "workers": selected_workers}


if __name__ == "__main__":
#     parser = argparse.ArgumentParser(description="Start the CLI Service")
#     # parser.add_argument("--config-ip", type=str, required=True, help="IP address of the configuration service")
#     # parser.add_argument("--host", type=str, default="0.0.0.0", help="Host IP for service")
#     # parser.add_argument("--port", type=int, default=5002, help="Port for service")

#     # args = parser.parse_args()
#     # CONFIG_SERVICE_IP = args.config_ip
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)