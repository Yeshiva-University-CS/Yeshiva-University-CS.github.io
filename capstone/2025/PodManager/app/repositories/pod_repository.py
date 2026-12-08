from typing import Annotated, List
from app.models.pod import Pod
from app.repositories.pod_repository_interface import PodRepositoryInterface
from sqlmodel import Session, select
from fastapi import Depends
from app.utils.db import get_session

class PodRepository(PodRepositoryInterface):

    def __init__(self, session: Annotated[Session, Depends(get_session)]):
        self.session = session

    def create_pod(self, pod: Pod) -> Pod:
        self.session.add(pod)
        self.session.commit()
        self.session.refresh(pod)
        return pod
    
    def get_pod(self, unique_id: str) -> Pod:
        return self.session.exec(select(Pod).where(Pod.id == unique_id)).first()
    
    def update_pod(self, unique_id: str, **kwargs) -> None:
        pod = self.get_pod(unique_id)
        for key, value in kwargs.items():
            setattr(pod, key, value)
        self.session.add(pod)
        self.session.commit()
        self.session.refresh(pod)
    
    def delete_pod(self, unique_id: str) -> None:
        pod = self.get_pod(unique_id)
        self.session.delete(pod)
        self.session.commit()

    def get_all_pods(self) -> List[Pod]:
        return self.session.exec(select(Pod)).all()
    
def get_pod_repository(session: Annotated[Session, Depends(get_session)]):
    return PodRepository(session)
