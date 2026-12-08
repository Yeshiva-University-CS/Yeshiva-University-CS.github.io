from storage_classes.storage_interface import EtcdInterface
import etcd3

class EtcdClient(EtcdInterface):
    def __init__(self):
        self.client = None

    def connect(self, host="127.0.0.1", port=2379):
        """Connect to etcd server"""
        self.client = etcd3.client(host=host, port=port)

    def get(self, key):
        """Get a single value from etcd"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        result = self.client.get(key)
        if result[0]:
            return result[0].decode()
        return None

    def get_prefix(self, prefix):
        """Get all values with matching prefix"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        values = self.client.get_prefix(prefix)
        return [(value[0].decode() if value[0] else None, value[1].key.decode()) 
                for value in values]

    def put(self, key, value):
        """Put a value into etcd"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        self.client.put(key, value)

    def delete(self, key):
        """Delete a value from etcd"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        self.client.delete(key)

    def watch(self, key):
        """Watch a key for changes"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        return self.client.watch(key)

    def watch_prefix(self, prefix):
        """Watch a prefix for changes"""
        if not self.client:
            raise ConnectionError("Not connected to etcd. Call connect() first")
        return self.client.watch_prefix(prefix)

