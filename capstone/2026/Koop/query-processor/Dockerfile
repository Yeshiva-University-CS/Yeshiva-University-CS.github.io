FROM maven:3.9.6-eclipse-temurin-21 AS builder

WORKDIR /build

# Copy poms first so the dependency-download layer is cached independently of source changes
COPY pom.xml .
COPY common-lib/pom.xml common-lib/
COPY query-processor/pom.xml query-processor/
COPY storage-node/pom.xml storage-node/
COPY system-tests/pom.xml system-tests/

# Download all dependencies. The BuildKit cache mount persists ~/.m2 across builds
# (shared with storage-node build via the same cache id).
RUN --mount=type=cache,id=maven-repo,target=/root/.m2 \
    mvn -pl query-processor -am dependency:go-offline -q

# Copy source and build
COPY . .
RUN --mount=type=cache,id=maven-repo,target=/root/.m2 \
    mvn -pl query-processor -am clean package -DskipTests -q

# ---- Runtime stage ----
FROM eclipse-temurin:21-jdk
WORKDIR /app

COPY --from=builder /build/query-processor/target/query-processor-1.0.jar app.jar

ENTRYPOINT ["java","-jar","/app/app.jar"]