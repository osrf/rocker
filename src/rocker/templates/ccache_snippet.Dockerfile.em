# ccache: install it if the image does not have it and put its compiler wrappers first on the PATH
RUN command -v ccache > /dev/null \
 || (apt-get update \
     && apt-get install -y --no-install-recommends ccache \
     && apt-get clean \
     && rm -rf /var/lib/apt/lists/*)
ENV PATH=/usr/lib/ccache:$PATH
