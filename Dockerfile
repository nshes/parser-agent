FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py utils.py schemas.py job_state.py hub_client.py invoke_common.py \
     parser_agent.py parser_service.py ./

EXPOSE 8001

CMD ["uvicorn", "parser_service:app", "--host", "0.0.0.0", "--port", "8001"]
