# Interface gráfica (Streamlit) do Simulador de Memória Virtual / MMU.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

WORKDIR /app

# Instala as dependências primeiro (melhor cache de build).
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código-fonte.
COPY *.py ./

EXPOSE 8501

# Sobe a interface acessível em http://localhost:8501
CMD ["streamlit", "run", "app.py", \
     "--server.address=0.0.0.0", "--server.port=8501", \
     "--browser.gatherUsageStats=false"]
