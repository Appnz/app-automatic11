FROM python:3.10-slim
RUN apt-get update && apt-get install -y --no-install-recommends git libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN git clone --depth=1 https://github.com/AUTOMATIC1111/stable-diffusion-webui /webui
COPY . /webui/extensions/app-automatic11
WORKDIR /webui
EXPOSE 7860
ENTRYPOINT ["./webui.sh", "--listen", "--api", "--skip-torch-cuda-test"]
