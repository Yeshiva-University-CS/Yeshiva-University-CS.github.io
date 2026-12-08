import re
from flask import Flask, request, send_file
import os
import glob

app = Flask(__name__)

UPLOADS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')

@app.route('/<bucket>/<key>', methods=['PUT'])
def put_object(bucket, key):
    print("fuck me")
    stream = request.stream
    file_path = os.path.join(UPLOADS, bucket, key)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, 'wb') as f:
        if 'x-amz-decoded-content-length' in request.headers:  # if chunked
            while True:
                line = stream.readline()
                if not line:
                    break
                # ensure it is a chunk signature
                match = re.match(b'([0-9a-fA-F]+);chunk-signature=[0-9a-fA-F]+\r\n', line)
                chunk_size = int(match.group(1), 16)
                if chunk_size == 0:
                    break
                chunk_data = stream.read(chunk_size)
                f.write(chunk_data)
                # Read the trailing \r\n after the chunk data
                stream.read(2)
        else:
            f.write(stream.read())

    # Save the content type
    content_type = request.headers.get('Content-Type', 'application/octet-stream')
    with open(f'{file_path}.mime', 'w') as f:
        f.write(content_type)

    return '', 200


@app.route('/<bucket>/<key>', methods=['GET'])
def get_object(bucket, key):
    file_path = os.path.join(UPLOADS, bucket, key)
    if os.path.exists(file_path):
        # Read the content type
        with open(f'{file_path}.mime', 'r') as f:
            content_type = f.read()
        print("whyyyyy")
        return send_file(file_path, mimetype=content_type)
    else:
        return 'File not found', 404


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
