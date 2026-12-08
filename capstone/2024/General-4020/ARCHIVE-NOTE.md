# Archive note: General-4020

This folder is an archived copy of the `main` branch of `S24-Capstone-Distributed/General-4020`, commit `559d844b4837`, taken on 2026-12-08 for the Y.C. C.S. capstone archive.

Git history and other branches are not included. To make the copy suitable for publication:

- credentials (passwords, tokens, API keys, values in `.env` files) were replaced with `REDACTED`;
- personal email addresses were replaced with `removed@example.invalid`;
- build output, compiled files, videos and archives were left out (listed below).

The code will not run without restoring the removed configuration.

## Files with redactions

- `Distributed Trade Service/README.md`
- `Distributed Trade Service/group-t1/README.md`
- `Distributed Trade Service/group-t2/README.md`
- `Distributed Trade Service/group-t3/README.md`
- `Distributed Trade Service/services/MarketValueCalculator/.env`
- `Distributed Trade Service/services/MarketValueCalculator/package-lock.json`
- `Distributed Trade Service/services/MongoSetup/sink_connector/observabilitysink.json`
- `Distributed Trade Service/services/PriceUpdateProducer/.env`
- `Distributed Trade Service/services/T1Deploy/.env`
- `Distributed Trade Service/services/T2Deploy/.env`
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/src/test/java/edu/yu/capstone/T2/backend/MongoDbConnection.java`
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/src/test/java/edu/yu/capstone/T2/backend/MongoToCsv.java`
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/src/test/java/edu/yu/capstone/T2/backend/TestPostToKafka.java`
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/src/test/java/edu/yu/capstone/T2/backend/TransactionTest.java`
- `Distributed Trade Service/services/T2Deploy/TradeService/Trade_Service.py`
- `Distributed Trade Service/services/T3Deploy/.env`
- `Distributed Trade Service/services/mongo/mongo-init/seeddb.sh`
- `Distributed Trade Service/services/mongo/mongo.Dockerfile`
- `Distributed Trade Service/services/postgres/Dockerfile`
- `Video Streaming Platform/README.md`
- `Video Streaming Platform/group-v2/README.md`
- `Video Streaming Platform/group-v3/README.md`

## Left out

- `Distributed Trade Service/services/T1Deploy/ClientDataRoutingService/target/`: target directory (generated or local tooling)
- `Distributed Trade Service/services/T1Deploy/HazelCast/target/`: target directory (generated or local tooling)
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/src/main/resources/observe-1.0-SNAPSHOT.jar`: compiled JAR
- `Distributed Trade Service/services/T2Deploy/Java_Mongo_Node/target/`: target directory (generated or local tooling)
- `Distributed Trade Service/services/T2Deploy/Java_Orchestrator_Node/.idea/`: .idea directory (generated or local tooling)
- `Distributed Trade Service/services/T2Deploy/Java_Orchestrator_Node/src/main/resources/observe-1.0-SNAPSHOT.jar`: compiled JAR
- `Distributed Trade Service/services/T2Deploy/Java_Orchestrator_Node/target/`: target directory (generated or local tooling)
