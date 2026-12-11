ARG BUILD_FROM
FROM ${BUILD_FROM}

# Standard library only, no pip, no extra packages. Python comes from the base image (build.yaml).
WORKDIR /app
# mower_local/ is copied next to this Dockerfile by tools/pack_addon.sh: the Supervisor builds this folder only.
COPY mower_local/ /app/mower_local/

# with-contenv: the base image clears the environment before CMD; SUPERVISOR_TOKEN comes from it
CMD ["/usr/bin/with-contenv", "python3", "-m", "mower_local", "/data/options.json", "/data"]
