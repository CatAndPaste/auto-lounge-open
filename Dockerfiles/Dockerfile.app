FROM zapchasti-base:latest
WORKDIR /app
COPY . ./app
ENV PYTHONPATH=/app
CMD ["uvicorn", "app.main:admin_app", "--host", "0.0.0.0", "--port", "8002", "--proxy-headers"]