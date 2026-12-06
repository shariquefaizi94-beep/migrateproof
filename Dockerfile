FROM eclipse-temurin:21-jdk
# JDK (not JRE): the tests JarProof generates run with the Java source launcher.
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv git \
 && rm -rf /var/lib/apt/lists/*
COPY . /src
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir /src && rm -rf /src
ENV PATH=/opt/venv/bin:$PATH
RUN useradd --create-home app
USER app
WORKDIR /home/app
# docker run --rm ghcr.io/shariquefaizi94-beep/migrateproof demo
# docker run --rm -v "$PWD:/home/app/work" ghcr.io/shariquefaizi94-beep/migrateproof diff work/old.jar work/new.jar --out work/report
ENTRYPOINT ["migrateproof"]
CMD ["demo"]
