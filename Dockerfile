FROM python:3.12-slim AS build
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir babel==2.16.0 \
 && pip install --no-cache-dir --prefix=/install .
COPY locales ./locales
RUN pybabel compile -d locales -D messages

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 TVIRTO_ROOT=/app
WORKDIR /app
COPY --from=build /install /usr/local
COPY --from=build /app/locales ./locales
COPY data ./data
COPY migrations ./migrations
RUN useradd --system --uid 10001 tvirto
USER tvirto
CMD ["python", "-m", "tvirto"]
