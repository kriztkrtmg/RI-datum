FROM python:3.11
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python3", "commission_statement_details_v2.py", "-env", "prod"]