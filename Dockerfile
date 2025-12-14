# Use official Python 3.11 image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    FLASK_APP=main.py \
    FLASK_RUN_HOST=0.0.0.0 \
    FLASK_RUN_PORT=5000

# Set working directory
WORKDIR /app

# Copy project files
COPY requirements.txt .
#COPY main.py .
#COPY repositories.py .
#COPY swagger.yaml .
#COPY database.py .
#COPY models.py .
#COPY schemas.py .
#COPY container.py .

#COPY config.yaml .



# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY static ./static

# Expose port
EXPOSE 5000

CMD ["sh", "-c", "python -c 'from database import init_db; init_db()' && flask run"]