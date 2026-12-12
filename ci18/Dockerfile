FROM debian:trixie-slim
# All package installation is confined to this image build. Execution is offline.
RUN apt-get -o Acquire::Retries=4 update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates python3.13 python3.13-venv util-linux procps ncurses-base \
      libasound2t64 libpulse0 libsamplerate0 libgtk-3-0t64 libltdl7 libncurses6 \
      libreadline8t64 libstdc++6 libmagic1t64 libseccomp2 libbz2-1.0 zlib1g && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /opt/ci18
COPY debian.sha256 requirements.txt fetch.py ./
RUN python3.13 -I -B fetch.py && \
    python3.13 -m venv /opt/venv && \
    /opt/venv/bin/python -I -B -m pip --isolated --disable-pip-version-check install \
      --no-cache-dir --retries 5 --no-deps --only-binary=:all: --require-hashes -r requirements.txt
COPY plan.json init launch.py run.sh verify.py pack.py ./
RUN chmod -R a+rX /opt/ci18 /opt/venv && command -v script && bash -n run.sh && /opt/venv/bin/python -I -B verify.py --check
USER 65534:65534
ENTRYPOINT ["/bin/bash", "/opt/ci18/run.sh"]
