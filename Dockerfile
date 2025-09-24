FROM ubuntu:oracular
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -yq install python3-pip python3-venv
COPY requirements.txt /app/
WORKDIR /app
RUN python3 -m venv /venv
RUN /venv/bin/pip3 install -r /app/requirements.txt
COPY akicurate/ /app/akicurate/
COPY models/ /app/models/
ENV DATASET_PATH="/state/"
ENTRYPOINT ["/venv/bin/python3", "-u", "-m", "akicurate.main", "--csv", "/data/history.csv"]
