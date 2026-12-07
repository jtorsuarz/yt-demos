FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY torneo.py demo.py ./
ENTRYPOINT ["python", "demo.py"]
CMD ["ayuda"]
