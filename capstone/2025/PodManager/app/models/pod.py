from sqlmodel import Field, SQLModel

class Pod(SQLModel, table=True):
    id: str = Field(primary_key=True)
    name: str
    service_name: str
    number_of_replicas: int
    # resources should be a JSON string
    resources: str
    container_id: str
    ip_address: str
    port: int | None = None
    status: str
    client_container_name: str
    client_container_id: str | None = None
    client_image_url: str
