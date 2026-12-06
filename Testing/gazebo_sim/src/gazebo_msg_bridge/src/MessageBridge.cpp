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

    // Wheel encoder: translational speed of the car, measured on the chassis
    geometry_msgs::msg::TwistWithCovarianceStamped msgWheelEncoder;
    msgWheelEncoder.header.frame_id = std::string(interf_frames_vehicle_chassis);
    msgWheelEncoder.header.stamp = timestamp;
    msgWheelEncoder.twist.twist.linear.x = rotSpeed * config_vehicle_wheels_radius;
    msgWheelEncoder.twist.covariance[0] = 0.01;
    ros_pub_wheelEncoder_->publish(msgWheelEncoder);

    // Steering angle of the front wheels
    sensor_msgs::msg::JointState msgSteeringAngle;
    msgSteeringAngle.header.frame_id = std::string(interf_frames_vehicle_chassis);
    msgSteeringAngle.header.stamp = timestamp;
    msgSteeringAngle.name.push_back("front_wheels");
    msgSteeringAngle.position.push_back(steeringAngle);
    msgSteeringAngle.velocity.push_back(steeringSpeed);
    ros_pub_steeringAngle_->publish(msgSteeringAngle);

    // Actual (ground truth) vehicle pose in the map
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
