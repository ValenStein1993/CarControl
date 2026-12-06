#include <cmath>
#include <string>

#include "gazebo_msg_bridge/MessageBridge.hpp"
#include <gz/plugin/Register.hh>
#include <gz/math/Pose3.hh>
#include <gz/sim/Util.hh>
#include "tf2/LinearMath/Quaternion.hpp"

#include "common/config_interface.hpp"
#include "common/config_veh.hpp"

MessageBridge::MessageBridge() = default;

MessageBridge::~MessageBridge() {
    if (executor_) {
        executor_->cancel();
    }

    if (ros_spin_thread_.joinable()) {
        ros_spin_thread_.join();
    }
}


void MessageBridge::Configure(const gz::sim::Entity &_entity,
    const std::shared_ptr<const sdf::Element> & /*_sdf*/,
    gz::sim::EntityComponentManager & /*_ecm*/,
    gz::sim::EventManager & /*_eventMgr*/) {

    modelEntity_ = _entity;

    if (!rclcpp::ok()) {
        rclcpp::init(0, nullptr);
    }

    ros_node_ = std::make_shared<rclcpp::Node>("gazebo_msg_bridge");
    executor_ = std::make_shared<rclcpp::executors::SingleThreadedExecutor>();
    executor_->add_node(ros_node_);
    ros_spin_thread_ = std::thread([this]() { executor_->spin(); });

    // use gazebo node to subscribe to the joint states and publish them via the ros2 node
    gz_node_.Subscribe("/wheel_states", &MessageBridge::callback_jointState, this);

    ros_pub_wheelEncoder_ = ros_node_->create_publisher<geometry_msgs::msg::TwistWithCovarianceStamped>(
        std::string(interf_topics_sensors_wheelencoder), 10);

    ros_pub_steeringAngle_ = ros_node_->create_publisher<sensor_msgs::msg::JointState>(
        std::string(interf_topics_sensors_steeringAngle), 10);

    ros_pub_positionAct_ = ros_node_->create_publisher<nav_msgs::msg::Odometry>(
        std::string(interf_topics_positionAct), 10);

    // IMU: the SDF sensor publishes on the same topic name in Gazebo, forward every sample to ROS
    ros_pub_imu_ = ros_node_->create_publisher<sensor_msgs::msg::Imu>(
        std::string(interf_topics_sensors_imu), 10);
    gz_node_.Subscribe(std::string(interf_topics_sensors_imu), &MessageBridge::callback_imu, this);
}


void MessageBridge::callback_imu(const gz::msgs::IMU &_msg) {
    sensor_msgs::msg::Imu msgImu;
    msgImu.header.frame_id = std::string(interf_frames_vehicle_imu);
    msgImu.header.stamp.sec = _msg.header().stamp().sec();
    msgImu.header.stamp.nanosec = _msg.header().stamp().nsec();

    msgImu.orientation.x = _msg.orientation().x();
    msgImu.orientation.y = _msg.orientation().y();
    msgImu.orientation.z = _msg.orientation().z();
    msgImu.orientation.w = _msg.orientation().w();

    msgImu.angular_velocity.x = _msg.angular_velocity().x();
    msgImu.angular_velocity.y = _msg.angular_velocity().y();
    msgImu.angular_velocity.z = _msg.angular_velocity().z();

    msgImu.linear_acceleration.x = _msg.linear_acceleration().x();
    msgImu.linear_acceleration.y = _msg.linear_acceleration().y();
    msgImu.linear_acceleration.z = _msg.linear_acceleration().z();

    // covariance = variance on the diagonal, from the noise configured for the simulated sensor
    const double varGyro = config_sensors_imu_stddev_yaw_rate * config_sensors_imu_stddev_yaw_rate;
    const double varAccel = config_sensors_imu_stddev_accel * config_sensors_imu_stddev_accel;
    for (int i : {0, 4, 8}) {
        msgImu.angular_velocity_covariance[i] = varGyro;
        msgImu.linear_acceleration_covariance[i] = varAccel;
    }

    ros_pub_imu_->publish(msgImu);
}


void MessageBridge::callback_jointState(const gz::msgs::Model &_msg) {
    std::lock_guard<std::mutex> lock(jointStateMutex_);
    lastJointState_ = _msg;
}

void MessageBridge::PostUpdate(
    const gz::sim::UpdateInfo &_info,
    const gz::sim::EntityComponentManager &_ecm) {

    // publish measurements every 100ms
    if (_info.simTime - lastPublishTime_ < std::chrono::milliseconds(100)) {
        return;
    }
    lastPublishTime_ = _info.simTime;

    rclcpp::Time timestamp(
        std::chrono::duration_cast<std::chrono::nanoseconds>(
        _info.simTime).count());

    // make local copy of joint state while mutex is locked
    gz::msgs::Model jointState;
    {
        std::lock_guard<std::mutex> lock(jointStateMutex_);
        jointState = lastJointState_;
    }

    for (const auto &joint : jointState.joint()) {

        if (joint.name() == "left_backwheel_joint") {
            leftWheelSpeed_ = joint.axis1().velocity();
        }
        else if (joint.name() == "right_backwheel_joint") {
            rightWheelSpeed_ = joint.axis1().velocity();
        }
        else if (joint.name() == "left_steering_joint") {
            leftSteeringSpeed_ = joint.axis1().velocity();
            leftSteeringPosition_ = joint.axis1().position();
        }
        else if (joint.name() == "right_steering_joint") {
            rightSteeringSpeed_ = joint.axis1().velocity();
            rightSteeringPosition_ = joint.axis1().position();
        }
    }

    const float rotSpeed = 0.5f * (leftWheelSpeed_ + rightWheelSpeed_);
    const float steeringAngle = 0.5f * (leftSteeringPosition_ + rightSteeringPosition_);
    const float steeringSpeed = 0.5f * (leftSteeringSpeed_ + rightSteeringSpeed_);

    geometry_msgs::msg::TwistWithCovarianceStamped msgWheelEncoder;
    msgWheelEncoder.header.frame_id = std::string(interf_frames_vehicle_chassis);
    msgWheelEncoder.header.stamp = timestamp;
    msgWheelEncoder.twist.twist.linear.x = rotSpeed * config_vehicle_wheels_radius;
    msgWheelEncoder.twist.covariance[0] = config_sensors_wheelencoder_stddev * config_sensors_wheelencoder_stddev;
    ros_pub_wheelEncoder_->publish(msgWheelEncoder);

    sensor_msgs::msg::JointState msgSteeringAngle;
    msgSteeringAngle.header.frame_id = std::string(interf_frames_vehicle_chassis);
    msgSteeringAngle.header.stamp = timestamp;
    msgSteeringAngle.name.push_back("front_wheels");
    msgSteeringAngle.position.push_back(steeringAngle);
    msgSteeringAngle.velocity.push_back(steeringSpeed);
    ros_pub_steeringAngle_->publish(msgSteeringAngle);

    nav_msgs::msg::Odometry msgState;
    msgState.header.frame_id = std::string(interf_frames_map);
    msgState.header.stamp = timestamp;
    msgState.child_frame_id = std::string(interf_frames_vehicle_chassis);

    const gz::math::Pose3d pose = gz::sim::worldPose(modelEntity_, _ecm);
    msgState.pose.pose.position.x = pose.Pos().X();
    msgState.pose.pose.position.y = pose.Pos().Y();

    tf2::Quaternion q;
    q.setRPY(0, 0, pose.Rot().Yaw());
    msgState.pose.pose.orientation.x = q.x();
    msgState.pose.pose.orientation.y = q.y();
    msgState.pose.pose.orientation.z = q.z();
    msgState.pose.pose.orientation.w = q.w();

    ros_pub_positionAct_->publish(msgState);
}

GZ_ADD_PLUGIN(
    MessageBridge,
    gz::sim::System,
    gz::sim::ISystemConfigure,
    gz::sim::ISystemPostUpdate
)
