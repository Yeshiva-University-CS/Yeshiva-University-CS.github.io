# Archive note: V3

This folder is an archived copy of the `main` branch of `S24-Capstone-Distributed/V3`, commit `0c206260bc18`, taken on 2026-12-08 for the Y.C. C.S. capstone archive.

Git history and other branches are not included. To make the copy suitable for publication:

- credentials (passwords, tokens, API keys, values in `.env` files) were replaced with `REDACTED`;
- personal email addresses were replaced with `removed@example.invalid`;
- build output, compiled files, videos and archives were left out (listed below).

The code will not run without restoring the removed configuration.

## Files with redactions

- `AWSUploader/src/main/java/S3Uploader.java`
- `MockV2Receiver/src/main/java/edu/yu/capstone/RabbitMQReceiver.java`
- `MongodbDriver/docker-compose.yml`
- `MongodbDriver/src/main/java/VideoMetadataManager.java`
- `VideoUpload/deployment.yml`
- `VideoUpload/src/main/resources/config.properties`
- `clientSide/package-lock.json`
- `clientSide/package.json`
- `deployment/streaming/deployment.yml`
- `deployment/upload/deployment.yml`
- `mongo-master/docker-compose.yml`
- `mongo-master/src/main/resources/application.yml`

## Left out

- `.DS_Store`: OS metadata
- `FileReceiver/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `MongoClientDemo/.idea/`: .idea directory (generated or local tooling)
- `RabbitMQ/.idea/`: .idea directory (generated or local tooling)
- `RabbitMQ/TestVideoRemer.mp4`: video
- `backEnd/.DS_Store`: OS metadata
- `backEnd/node_modules/`: node_modules directory (generated or local tooling)
- `backEnd/src/.DS_Store`: OS metadata
- `backEnd/src/server/fakeFlix-uploads/WhatsApp Video 2024-02-02 at 11.24.57.mp4`: video
- `mongo-master/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `mongodb-demo/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `streaming/src/main/resources/example hls files/Test1/1080p/segment_00000.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/1080p/segment_00001.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/1080p/segment_00002.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/240p/segment_00000.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/240p/segment_00001.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/240p/segment_00002.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/480p/segment_00000.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/480p/segment_00001.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/480p/segment_00002.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/720p/segment_00000.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/720p/segment_00001.ts`: video segment
- `streaming/src/main/resources/example hls files/Test1/720p/segment_00002.ts`: video segment
