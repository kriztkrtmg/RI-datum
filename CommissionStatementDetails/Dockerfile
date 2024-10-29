FROM python:3.11
WORKDIR /app
COPY requirements.txt connection.py commission_statement_details_v3.py queries_and_configs.py config.ini .
RUN pip3 install --no-cache-dir -r requirements.txt
CMD ["python3", "commission_statement_details_v3.py", "-env", "prod", "-reset", "y"]