from flask import Flask, request, jsonify
import hazelcast

app = Flask(__name__)

# Configure Near Cache
near_cache_config = hazelcast.config.NearCacheConfig()
near_cache_config.invalidate_on_change = True

# Initialize Hazelcast Client with Near Cache configuration
client = hazelcast.HazelcastClient(
    near_caches={
        "my-distributed-map": near_cache_config
    }
)
my_map = client.get_map("my-distributed-map").blocking()

@app.route('/put', methods=['POST'])
def put_value():
    key = request.json.get('key')
    value = request.json.get('value')
    my_map.put(key, value)
    return jsonify({'message': 'Value added successfully'}), 200

@app.route('/get/<key>', methods=['GET'])
def get_value(key):
    value = my_map.get(key)
    return jsonify({'value': value}), 200

if __name__ == '__main__':
    app.run(debug=True)
