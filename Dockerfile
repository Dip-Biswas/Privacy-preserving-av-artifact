# Evaluation image: Ubuntu 24.04 (as on the crawl VMs) + Google Chrome + Xvfb
# + uv + Python 3.13, with the locked analysis and crawler environments
# installed. Experiments E1-E4 of the artifact appendix run inside it with no
# other dependency on the host than Docker.
#
# Build (from the repository root; a few minutes, needs Internet access):
#   docker build --platform linux/amd64 -t av-artifact .
# Run an experiment, keeping its results in ./outputs on the host:
#   docker run --platform linux/amd64 --rm --shm-size=2g \
#     -v "$PWD/outputs:/artifact/outputs" av-artifact bash scripts/reproduce_paper.sh
#
# Google Chrome for Linux is published for x86-64 only, hence linux/amd64; on
# ARM64 hosts (e.g. Apple silicon) Docker runs the image under emulation.
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_INSTALL_DIR=/opt/uv-python \
    UV_CACHE_DIR=/opt/uv-cache

RUN apt-get update -y \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl wget gnupg xvfb xauth coreutils tar gzip unzip \
 && wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
 && apt-get install -y --no-install-recommends ./google-chrome-stable_current_amd64.deb \
 && rm -f google-chrome-stable_current_amd64.deb \
 && rm -rf /var/lib/apt/lists/* \
 && google-chrome --version

# ChromeDriver for the installed Chrome, from Chrome for Testing: the exact
# version if published, else the latest release of the same major version.
# With it on PATH and SE_OFFLINE set, Selenium never downloads a driver when an
# experiment runs, so networks that block the driver download do not matter.
RUN CHROME_VERSION="$(google-chrome --version | grep -oE '[0-9]+(\.[0-9]+){3}')" \
 && CFT=https://storage.googleapis.com/chrome-for-testing-public \
 && { wget -q -O /tmp/chromedriver.zip "$CFT/$CHROME_VERSION/linux64/chromedriver-linux64.zip" \
   || wget -q -O /tmp/chromedriver.zip "$CFT/$(wget -qO- "https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_${CHROME_VERSION%%.*}")/linux64/chromedriver-linux64.zip"; } \
 && unzip -q -j /tmp/chromedriver.zip chromedriver-linux64/chromedriver -d /usr/local/bin \
 && rm -f /tmp/chromedriver.zip \
 && chromedriver --version
ENV SE_OFFLINE=true

COPY --from=ghcr.io/astral-sh/uv:0.10.3 /uv /uvx /usr/local/bin/
RUN uv python install 3.13 && uv cache clean

WORKDIR /artifact

# Dependencies first (cached across rebuilds), then the rest of the repository.
COPY analysis/pyproject.toml analysis/uv.lock analysis/.python-version analysis/
COPY crawl/crawler/pyproject.toml crawl/crawler/uv.lock crawl/crawler/.python-version crawl/crawler/
RUN cd analysis && uv sync --frozen \
 && cd ../crawl/crawler && uv sync --frozen \
 && uv cache clean

COPY . .
RUN cd analysis && uv sync --frozen \
 && cd ../crawl/crawler && uv sync --frozen \
 && uv cache clean \
 && cd ../../data && sha256sum -c --quiet SHA256SUMS \
 && mkdir -p /artifact/outputs

CMD ["bash"]
