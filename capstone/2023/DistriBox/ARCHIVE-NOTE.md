# Archive note: DistriBox

This folder is an archived copy of the `main` branch of `yolshin/DistriBox`, commit `45ca88343c25`, taken on 2026-12-08 for the Y.C. C.S. capstone archive.

Git history and other branches are not included. To make the copy suitable for publication:

- credentials (passwords, tokens, API keys, values in `.env` files) were replaced with `REDACTED`;
- personal email addresses were replaced with `removed@example.invalid`;
- build output, compiled files, videos and archives were left out (listed below).

The code will not run without restoring the removed configuration.

## Files with redactions

- `docker/docker-compose.fds.yml`
- `fds/docker-compose.fds.yml`
- `fds/docker-compose.testing.yml`
- `fds/src/main/resources/application-dev.properties`
- `fds/src/main/resources/application.properties`
- `fds/src/test/resources/application.properties`

## Left out

- `aps/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `fds/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `fss/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `project/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
