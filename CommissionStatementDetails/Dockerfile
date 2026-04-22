# Lambda-compatible
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements and install dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r requirements.txt

COPY config.ini ${LAMBDA_TASK_ROOT}/
COPY connection.py ${LAMBDA_TASK_ROOT}/
COPY queries_and_configs.py ${LAMBDA_TASK_ROOT}/
COPY csd_for_pipeline_run_v4.py ${LAMBDA_TASK_ROOT}/
COPY lambda_handler.py ${LAMBDA_TASK_ROOT}/

CMD ["lambda_handler.lambda_handler"]
