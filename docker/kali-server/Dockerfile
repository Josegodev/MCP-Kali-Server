FROM kalilinux/kali-rolling

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

WORKDIR /opt/mcp-kali-server

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        dirb \
        enum4linux \
        exploitdb \
        gobuster \
        hydra \
        iproute2 \
        john \
        net-tools \
        nikto \
        nmap \
        python3 \
        python3-pip \
        python3-venv \
        sqlmap \
        wpscan \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.kali.txt ./requirements.kali.txt

RUN python3 -m venv /opt/mcp-kali-venv \
    && /opt/mcp-kali-venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/mcp-kali-venv/bin/pip install --no-cache-dir -r requirements.kali.txt

COPY docker/kali-server/entrypoint.sh /usr/local/bin/kali-server-entrypoint
RUN chmod +x /usr/local/bin/kali-server-entrypoint

EXPOSE 5000

ENTRYPOINT ["/usr/local/bin/kali-server-entrypoint"]
