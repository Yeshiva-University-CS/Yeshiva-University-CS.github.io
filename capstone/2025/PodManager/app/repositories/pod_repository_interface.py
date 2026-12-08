from abc import ABC, abstractmethod
from app.models.pod import Pod
from typing import List

class PodRepositoryInterface(ABC):
    @abstractmethod
    def create_pod(self, pod: Pod) -> Pod:
        pass

    @abstractmethod
    def get_pod(self, unique_id: str) -> Pod:
        pass

    @abstractmethod
    def update_pod(self, unique_id: str, **kwargs) -> None:
        pass

    @abstractmethod
    def delete_pod(self, unique_id: str) -> None:
        pass

    @abstractmethod
    def get_all_pods(self) -> List[Pod]:
        pass
