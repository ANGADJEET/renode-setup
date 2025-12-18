# Dockerfile

FROM ubuntu:22.04

ARG http_proxy

ARG https_proxy

ENV http_proxy=${http_proxy}

ENV https_proxy=${https_proxy}

ENV DEBIAN_FRONTEND=noninteractive


# 1) Install system deps + Python

RUN apt-get update && \
apt-get install -y --no-install-recommends \
python3 python3-venv python3-pip \
git wget unzip curl ca-certificates \
libssl-dev libicu-dev libpng-dev && \
rm -rf /var/lib/apt/lists/*

# 3) Install Antmicro packages & download Renode

COPY requirements.txt ./

# Copy your custom CA certificates into the image

COPY ca-certificates/ /usr/local/share/ca-certificates/

# Update the system certificate store to include your custom certs

RUN update-ca-certificates

RUN python3 -m pip install --upgrade pip && \
python3 -m pip install --no-cache-dir -r requirements.txt && \
renode-run download --renode-variant dotnet-portable
# Copy the worker script into the container at /app
COPY emulator.py /app/emulator.py

# Set the default working directory for the container.
# The `run_emulation_in_docker` function will mount the job-specific
# files into a /work directory, but this sets a default location.
WORKDIR /app

CMD ["python3", "emulator.py"]