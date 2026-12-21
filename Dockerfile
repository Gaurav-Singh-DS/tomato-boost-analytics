FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python fetch_data.py && python build.py --source /app/data && python analyze.py && python bonus.py && python make_readout.py
EXPOSE 8000
CMD ["python","server.py"]
