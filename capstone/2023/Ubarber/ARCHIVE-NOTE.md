# Archive note: Ubarber

This folder is an archived copy of the `deployable` branch of `YCCS-DS-Capstone-Group-B/Ubarber`, commit `9ebf6d176a83`, taken on 2026-12-08 for the Y.C. C.S. capstone archive.

Git history and other branches are not included. To make the copy suitable for publication:

- credentials (passwords, tokens, API keys, values in `.env` files) were replaced with `REDACTED`;
- personal email addresses were replaced with `removed@example.invalid`;
- build output, compiled files, videos and archives were left out (listed below).

The code will not run without restoring the removed configuration.

## Files with redactions

- `backend/src/main/java/services/ListEBSEnvironmentInstances.java`
- `backend/src/main/java/utils/ShardingUtils.java`
- `database/h2Logs.txt`
- `database/h2Logs.txt.1`
- `database/h2logs2.txt`
- `testing/src/main/java/barbers.json`

## Left out

- `backend/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `backend/node_modules/`: node_modules directory (generated or local tooling)
- `backend.zip`: zip archive (duplicate of source)
- `database/.mvn/wrapper/maven-wrapper.jar`: compiled JAR
- `database/files/db.mv.db`: runtime database file
- `database/files/db.trace.db`: runtime database file
- `database/files/db1.mv.db`: runtime database file
- `database/files/db1.trace.db`: runtime database file
- `database/files/db2.mv.db`: runtime database file
- `database/files/db2.trace.db`: runtime database file
