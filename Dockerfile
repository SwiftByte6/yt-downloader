# Start with a standard Python 3.11 environment
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Install FFmpeg using Debian's package manager
RUN apt-get update && apt-get install -y ffmpeg

# Copy the requirements file and install Python packages
COPY requirements.txt requirements.txt
RUN pip install -r requirements.txt

# Copy the rest of your application code
COPY . .

# Expose the port Gunicorn will run on
EXPOSE 10000

# Command to run the application using Gunicorn
CMD ["gunicorn", "--workers", "1", "--bind", "0.0.0.0:10000", "app:app"]