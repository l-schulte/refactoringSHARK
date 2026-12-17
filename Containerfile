FROM python:3.12-slim-trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    openjdk-21-jre-headless \
    unzip \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV REFACTORMINER_HOME=/opt/refactoringminer

# The RefactoringMiner release with our patched swc4j, the same as in refactoringSHARK.def.
COPY install_refactoringminer.sh /refactoringSHARK/
COPY third_party /refactoringSHARK/third_party
RUN bash /refactoringSHARK/install_refactoringminer.sh

RUN pip install --no-cache-dir \
    "mongoengine>=0.23.1" \
    "pymongo>=3.12.2" \
    "pycoshark @ git+https://github.com/smartshark/pycoSHARK.git@a4f40fae45f113be263699c3b3a3d3ea398728b9"

ARG PYCOSHARK_SPEC=""
COPY . /refactoringSHARK
RUN pip install --no-cache-dir --no-deps /refactoringSHARK \
    && if [ -n "$PYCOSHARK_SPEC" ]; then pip install --no-cache-dir --no-deps --force-reinstall "$PYCOSHARK_SPEC"; fi
