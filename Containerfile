# Stage 1: Build the patched RefactoringMiner from tools/RefactoringMiner_fork
FROM eclipse-temurin:21-jdk AS builder

WORKDIR /app
COPY tools/RefactoringMiner_fork /app
RUN ./gradlew installDist --no-daemon -x test

# Stage 2: Runtime image for refactoringSHARK
FROM python:3.12-slim-trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY --from=eclipse-temurin:21-jre /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
ENV PATH=/opt/java/openjdk/bin:${PATH}

COPY --from=builder /app/build/install/RefactoringMiner /opt/refactoringminer
RUN chmod +x /opt/refactoringminer/bin/RefactoringMiner
ENV REFACTORMINER_HOME=/opt/refactoringminer

RUN pip install --no-cache-dir \
    "mongoengine>=0.23.1" \
    "pymongo>=3.12.2" \
    "pycoshark @ git+https://github.com/smartshark/pycoSHARK.git@2.0.2"

ARG PYCOSHARK_SPEC=""
COPY refactoringSHARK_fork /refactoringSHARK
RUN pip install --no-cache-dir --no-deps /refactoringSHARK \
    && if [ -n "$PYCOSHARK_SPEC" ]; then pip install --no-cache-dir --no-deps --force-reinstall "$PYCOSHARK_SPEC"; fi
