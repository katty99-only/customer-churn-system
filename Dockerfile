# syntax=docker/dockerfile:1
# 客户流失分析及预测系统 —— 可直接跑的镜像
# 构建： docker build -t churn-app:latest .
# 运行： docker run --rm -p 8501:8501 churn-app:latest
# 说明：镜像内不连 MySQL，应用会自动退到 data/processed/churn_clean.csv（data.load_customers 的兜底逻辑）

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    MPLBACKEND=Agg

WORKDIR /app

# libgomp1：scikit-learn / numpy 的 OpenMP 运行时
# fonts-noto-cjk：matplotlib 出中文图不缺字（不带会显示方块）
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

COPY deploy/requirements-lock.txt /app/requirements-lock.txt
RUN pip install --no-cache-dir -r /app/requirements-lock.txt

COPY . /app

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).status == 200 else 1)"

CMD ["streamlit", "run", "src/app/app.py", \
     "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", \
     "--server.fileWatcherType=none"]
