FROM golang:1.26-alpine AS builder

WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /app/backend-report .

FROM alpine:3.24

RUN apk add --no-cache ca-certificates \
    && addgroup -S app \
    && adduser -S -D -H -G app app
WORKDIR /app
COPY --from=builder --chown=app:app /app/backend-report /app/backend-report
USER app
EXPOSE 8080
ENTRYPOINT ["/app/backend-report"]
