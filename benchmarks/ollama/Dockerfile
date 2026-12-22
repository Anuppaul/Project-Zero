FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    gcc libc6-dev libgtk-3-dev python3 python3-pyatspi at-spi2-core xvfb xauth dbus-x11 \
    xdotool fonts-dejavu-core pkg-config && rm -rf /var/lib/apt/lists/*
COPY tests/cases.py tests/gui.py tests/pz002.py tests/pz002_gui.py /opt/pz/tests/
COPY verification/decode.py /opt/pz/verification/
COPY benchmarks/engine/evaluate.py /opt/pz/evaluate_base.py
COPY benchmarks/ollama/evaluate.py /opt/pz/evaluate.py
RUN groupadd --gid 10001 pzrunner && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /tmp --shell /usr/sbin/nologin pzrunner && \
    mkdir -p /work /input && chmod 755 /opt/pz /opt/pz/tests /opt/pz/verification
ENV HOME=/tmp XDG_CACHE_HOME=/tmp/cache XDG_CONFIG_HOME=/tmp/config LANG=C.UTF-8
USER 10001:10001
WORKDIR /work
ENTRYPOINT ["/usr/bin/python3", "/opt/pz/evaluate.py"]
