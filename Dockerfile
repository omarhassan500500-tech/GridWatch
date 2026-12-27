FROM python:3.13-slim
WORKDIR /srv/gridwatch
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN grep -Eiv '^(pywin32|pypiwin32|pywinpty|windows-curses|win32-setctime|pyreadline3)==' requirements.txt > /tmp/linux.txt && python -m pip install --no-cache-dir -r /tmp/linux.txt
COPY docker_config.py config.py
COPY app/ app/
COPY migrations/ migrations/
COPY tests/test_gridwatch.py tests/test_gridwatch.py
RUN mkdir -p /srv/gridwatch/logs && chown 10001:10001 /srv/gridwatch/logs
COPY tests/test_security.py tests/test_security.py
USER 10001
EXPOSE 5000
CMD ["python","-m","flask","--app","app","run","--host=0.0.0.0"]

