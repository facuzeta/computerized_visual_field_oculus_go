FROM python:3.13-alpine
RUN apk add --no-cache openssl && mkdir /data && chmod 1777 /data
WORKDIR /srv/vf
COPY server.py visor.py monitor.html LICENSE NOTICE ./
COPY app ./app
ENV VF_DATA=/data VF_BIND=0.0.0.0 VF_MONITOR_BIND=0.0.0.0 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 1000:1000
CMD ["python3", "server.py"]
