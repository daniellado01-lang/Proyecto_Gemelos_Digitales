FROM python:3.12-slim
WORKDIR /app
COPY *.py ./
COPY data ./data
COPY web ./web
CMD ["python","server.py","twin","--bind","0.0.0.0"]
