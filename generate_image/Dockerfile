FROM --platform=linux/amd64 ubuntu:20.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    bzip2 ca-certificates curl libgl1 libglu1-mesa libx11-6 libxi6 \
    libxrender1 libxxf86vm1 && \
    rm -rf /var/lib/apt/lists/*

RUN curl -L --fail \
    https://download.blender.org/release/Blender2.79/blender-2.79b-linux-glibc219-x86_64.tar.bz2 \
    -o /tmp/blender.tar.bz2 && \
    mkdir -p /opt/blender && \
    tar -xjf /tmp/blender.tar.bz2 --strip-components=1 -C /opt/blender && \
    rm /tmp/blender.tar.bz2

ENV PATH=/opt/blender:$PATH
WORKDIR /workspace/clevr-dataset-gen/image_generation
ENTRYPOINT ["/opt/blender/blender", "--background", "-noaudio"]
