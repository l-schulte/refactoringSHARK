# Stage 1: Build the patched RefactoringMiner from tools/RefactoringMiner_fork
FROM eclipse-temurin:21-jdk AS builder

WORKDIR /app
COPY tools/RefactoringMiner_fork /app
RUN ./gradlew installDist --no-daemon -x test

# Stage 2: Runtime image for refactoringSHARK
FROM python:3.9-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY --from=eclipse-temurin:21-jre /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
ENV PATH=/opt/java/openjdk/bin:${PATH}

COPY --from=builder /app/build/install/RefactoringMiner /opt/refactoringminer
RUN chmod +x /opt/refactoringminer/bin/RefactoringMiner
ENV REFACTORMINER_HOME=/opt/refactoringminer

ARG PYCOSHARK_SPEC=""
COPY refactoringSHARK_fork /refactoringSHARK
RUN pip3 install --no-cache-dir /refactoringSHARK \
    && if [ -n "$PYCOSHARK_SPEC" ]; then pip3 install --no-cache-dir --no-deps --force-reinstall "$PYCOSHARK_SPEC"; fi
