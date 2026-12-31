FROM golang:1.24.8-bookworm@sha256:4ed690d6649d63c312b99a6120025ec79ce3b542968a37da53d6236c7c61a848 AS build
ENV CGO_ENABLED=0 GOTOOLCHAIN=local
RUN go install github.com/minio/minio@v0.0.0-20251015172955-9e49d5e7a648
RUN go install github.com/minio/mc@v0.0.0-20250813083541-7394ce0dd2a8

FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN useradd --create-home --uid 10001 siteproof && install -d -o siteproof /data
COPY --from=build /go/bin/minio /go/bin/mc /usr/local/bin/
USER siteproof
CMD ["minio", "server", "/data"]
