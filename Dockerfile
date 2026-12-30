FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY SourceCode SourceCode
COPY Data Data
USER 65534
CMD ["uvicorn","SourceCode.main:app","--host","0.0.0.0","--port","8000","--no-proxy-headers"]
