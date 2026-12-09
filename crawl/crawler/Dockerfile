# Crawler image: Ubuntu 24.04 + Google Chrome + Xvfb + uv.
#
# Build (from crawl/crawler/):
#   docker build --platform linux/amd64 -t av-crawler .
# Smoke test (writes HTML to ./pages on the host):
#   mkdir -p pages && printf 'deadbeefdeadbeefdeadbeefdeadbeef\n' > pages/seed.txt
#   docker run --platform linux/amd64 --rm --shm-size=2g -v "$PWD/pages:/data" -v "$PWD/../lists:/lists:ro" av-crawler \
#     /lists/example-domains.csv -n 1 -w 0 --seed-file /data/seed.txt \
#     --container-output-dir /data --num-targets 3
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_INSTALL_DIR=/opt/uv-python

RUN apt-get update -y \
 && apt-get install -y --no-install-recommends ca-certificates curl wget gnupg xvfb xauth unzip \
 && wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
 && apt-get install -y --no-install-recommends ./google-chrome-stable_current_amd64.deb \
 && rm -f google-chrome-stable_current_amd64.deb \
 && rm -rf /var/lib/apt/lists/*

# ChromeDriver for the installed Chrome (see the repository-root Dockerfile).
RUN CHROME_VERSION="$(google-chrome --version | grep -oE '[0-9]+(\.[0-9]+){3}')" \
 && CFT=https://storage.googleapis.com/chrome-for-testing-public \
 && { wget -q -O /tmp/chromedriver.zip "$CFT/$CHROME_VERSION/linux64/chromedriver-linux64.zip" \
   || wget -q -O /tmp/chromedriver.zip "$CFT/$(wget -qO- "https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_${CHROME_VERSION%%.*}")/linux64/chromedriver-linux64.zip"; } \
 && unzip -q -j /tmp/chromedriver.zip chromedriver-linux64/chromedriver -d /usr/local/bin \
 && rm -f /tmp/chromedriver.zip \
 && chromedriver --version
ENV SE_OFFLINE=true

COPY --from=ghcr.io/astral-sh/uv:0.10.3 /uv /uvx /usr/local/bin/

RUN useradd --create-home crawler
WORKDIR /home/crawler/app
COPY --chown=crawler:crawler pyproject.toml uv.lock .python-version ./
RUN uv python install 3.13 && chmod -R a+rX /opt/uv-python
USER crawler
RUN uv sync --frozen --no-dev
COPY --chown=crawler:crawler crawl.py main.py ./

ENTRYPOINT ["uv", "run", "--frozen", "--no-dev", "python", "main.py"]
