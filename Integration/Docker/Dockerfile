# ---------- shared ----------
FROM ros:jazzy-ros-base AS app
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake python3-colcon-common-extensions \
        ros-jazzy-cartographer-ros ros-jazzy-tf2-ros ros-jazzy-tf2-geometry-msgs \
        ros-jazzy-foxglove-bridge ros-jazzy-rosbag2-storage-mcap \
        libopencv-dev libeigen3-dev python3-jinja2 python3-yaml python3-numpy \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /carcontrol
COPY App/src App/src
COPY Integration/Scripts Integration/Scripts

# ---------- target 1: Gazebo ----------
FROM app AS gazebo
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-ros-gz libegl1 libegl-mesa0 libgl1-mesa-dri && rm -rf /var/lib/apt/lists/*
COPY Testing/gazebo_sim Testing/gazebo_sim
RUN . /opt/ros/jazzy/setup.sh && cd Testing/gazebo_sim/scripts && ./build_app.sh && rm -rf App/build App/log
RUN . /opt/ros/jazzy/setup.sh && cd Testing/gazebo_sim/scripts && ./build_sim.sh && rm -rf Testing/gazebo_sim/build Testing/gazebo_sim/log
ENV LIBGL_ALWAYS_SOFTWARE=1
ENTRYPOINT ["/carcontrol/Testing/gazebo_sim/scripts/run_sim.sh"]

# ---------- target 2: CARLA  ----------
FROM app AS carla
RUN apt-get update && apt-get install -y --no-install-recommends python3-pip \
    && pip install --break-system-packages carla==0.9.16 \
    && rm -rf /var/lib/apt/lists/*
COPY Testing/carla_sim/src Testing/carla_sim/src
RUN . /opt/ros/jazzy/setup.sh && cd App \
    && colcon build --cmake-args -DVEHICLE_CONFIG=/carcontrol/App/Testing/carla_sim/src/model/src/config.yaml -DCMAKE_BUILD_TYPE=Release && rm -rf build log
RUN . /opt/ros/jazzy/setup.sh && . App/install/setup.sh && cd Testing/carla_sim \
    && colcon build && rm -rf build log