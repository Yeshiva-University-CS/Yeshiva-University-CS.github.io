from abc import ABC, abstractmethod

class EtcdInterface(ABC):
    @abstractmethod
    def connect(self, host: str, port: int):
        pass

    @abstractmethod
    def get(self, key: str):
        pass

    @abstractmethod 
    def get_prefix(self, prefix: str):
        pass

    @abstractmethod
    def put(self, key: str, value: str):
        pass

    @abstractmethod
    def delete(self, key: str):
        pass

    @abstractmethod
    def watch(self, key: str):
        pass

    @abstractmethod
    def watch_prefix(self, prefix: str):
        pass