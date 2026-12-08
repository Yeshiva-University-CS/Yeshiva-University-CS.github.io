from storage_interface.storage_service_wrapper import StorageFactory, StorageService

class TestStorageServiceWrapper:
    def test_get_storage_service(self):
        storage = StorageFactory.create('test')
        assert storage is not None

        storage.data['test'] = 'hello world'
        assert storage.data['test'] == 'hello world'

        assert storage.get('test') == 'hello world'

    def test_put_storage_service(self):
        storage = StorageFactory.create('test')
        storage.put('test', 'hello world')
        assert storage.data['test'] == 'hello world'
        assert storage.get('test') == 'hello world'
    
    def test_delete_storage_service(self):
        storage = StorageFactory.create('test')
        storage.put('test', 'hello world')
        assert storage.data['test'] == 'hello world'
        storage.delete('test')
        assert 'test' not in storage.data
        assert storage.get('test') is None
    
    def test_get_prefix_storage_service(self):
        storage = StorageFactory.create('test')
        storage.put('test1', 'hello world')
        storage.put('test2', 'hello world')
        storage.put('test3', 'hello world')
        assert len(storage.get_prefix('test')) == 3
        assert (storage.get_prefix('test') == {'test1': 'hello world', 'test2': 'hello world', 'test3': 'hello world'})
        assert len(storage.get_prefix('test1')) == 1
        assert len(storage.get_prefix('nonexistent')) == 0

    def test_delete_prefix_storage_service(self):
        storage = StorageFactory.create('test')
        storage.put('test1', 'hello world')
        storage.put('test2', 'hello world')
        storage.put('test3', 'hello world')
        assert len(storage.get_prefix('test')) == 3
        storage.delete_prefix('test')
        assert len(storage.get_prefix('test')) == 0
        assert len(storage.get_prefix('nonexistent')) == 0

    def test_get_service_instances(self):
        storage = StorageFactory.create('test')
        storage.put('/nodes/test/deployed/1', None)
        storage.put('/nodes/test/deployed/2', None)
        storage.put('/nodes/test/deployed/3', None)
        assert len(storage.get_service_instances_deployed_on_worker('test')) == 3
        assert storage.get_service_instances_deployed_on_worker('test') == ['/nodes/test/deployed/1', '/nodes/test/deployed/2', '/nodes/test/deployed/3']
        assert len(storage.get_service_instances_deployed_on_worker('nonexistent')) == 0
    
