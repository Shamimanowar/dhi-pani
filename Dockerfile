# pull official base image
FROM python:3.12-slim

LABEL maintainer="shm.anowar@gmail.com"
LABEL vendor="DHII"

# set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
PYTHONUNBUFFERED=1 \
PIP_NO_CACHE_DIR=off \
PIP_DISABLE_PIP_VERSION_CHECK=on \
PIP_DEFAULT_TIMEOUT=100 \
POETRY_HOME="/opt/poetry" \
POETRY_NO_INTERACTION=1

ENV POETRY_VERSION=1.7.1

ENV HOME=/usr/src
ENV APP_HOME=$HOME/app

# install system dependencies
RUN apt-get update \
    && apt-get install --no-install-recommends -y bash build-essential curl gettext wget \
    libpq5 libpq-dev gcc python3-dev python3-setuptools postgresql postgresql-contrib \
    libtiff5-dev libjpeg62-turbo-dev libopenjp2-7-dev zlib1g-dev \
    libfreetype6-dev liblcms2-dev libwebp-dev tcl8.6-dev tk8.6-dev python3-tk \
    libharfbuzz-dev libfribidi-dev libxcb1-dev netcat-openbsd \
  # Cleaning cache:
  && apt-get autoremove -y && apt-get clean -y && rm -rf /var/lib/apt/lists/*

# install build dependencies
RUN pip install --upgrade pip
RUN pip install setuptools

RUN pip install "poetry==$POETRY_VERSION"
RUN poetry config virtualenvs.create false

# set work directory
WORKDIR $APP_HOME

# install project dependencies
COPY ./poetry.lock .
COPY ./pyproject.toml .

RUN poetry install --no-root

# copy entrypoint.sh explicitly to ensure it exists in the container
COPY ./entrypoint.sh .

# Running as non-root user:
RUN adduser --system --group ironbase

# copy project 
COPY . .

# create the appropriate ext directories and set permissions
RUN mkdir -p static/ media/ logs/ \
    && chmod -R 777 static/ media/ logs/

# Change ownership of the entire application directory to ironbase user
USER root
RUN chown -R ironbase:ironbase $APP_HOME

USER ironbase

RUN touch -f logs/debug.log \
    && touch -f logs/debug_json.log

# prep entrypoint script
RUN sed -i 's/\r$//g' entrypoint.sh
RUN chmod +x entrypoint.sh

# run entrypoint.sh
# ENTRYPOINT ["/usr/src/app/entrypoint.sh"]
# CMD ["python3", "manage.py", "runserver_plus", "0.0.0.0:8000"]

# run entrypoint.sh
ENTRYPOINT ["/usr/src/app/entrypoint.sh"]
