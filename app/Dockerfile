FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
# 架空の初期データ（seed_data.py が作る）。external と shared は root の所有、bundles と meta だけをアプリが書ける
RUN python3 seed_data.py /app/data && chown -R 10001:10001 /app/data/bundles /app/data/meta
USER 10001:10001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
