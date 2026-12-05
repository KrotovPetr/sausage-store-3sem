FROM maven:3.8.2-openjdk-16-slim AS builder

ARG VERSION=0.0.0
ENV VERSION=${VERSION}
WORKDIR /usr/src/app
COPY pom.xml checkstyle.xml ./
COPY src ./src
RUN mvn -B -ntp package

FROM eclipse-temurin:17-jre-alpine

ARG VERSION=0.0.0
RUN apk add --no-cache dumb-init curl ca-certificates \
    && addgroup -S -g 10001 jaruser \
    && adduser -S -D -H -u 10001 -s /sbin/nologin -G jaruser jaruser \
    && mkdir -p /logs/reports \
    && chown -R jaruser:jaruser /logs
WORKDIR /app
COPY --from=builder --chown=jaruser:jaruser \
    /usr/src/app/target/sausage-store-${VERSION}.jar /app/sausage-store.jar
EXPOSE 8080
USER 10001:10001
ENTRYPOINT ["dumb-init", "--", "java", "-Dmyserver.bindPort=8080", "-jar", "/app/sausage-store.jar"]
