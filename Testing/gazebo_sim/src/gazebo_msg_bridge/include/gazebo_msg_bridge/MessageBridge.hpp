#pragma once

#include <chrono>
#include <mutex>
#include <thread>

#include <gz/sim/System.hh>
#include <gz/sim/EntityComponentManager.hh>
#include <gz/msgs/model.pb.h>
#include <gz/msgs/imu.pb.h>
#include <gz/transport/Node.hh>

#include <rclcpp/rclcpp.hpp>
#include <rclcpp/executors/single_threaded_executor.hpp>
#include <geometry_msgs/msg/twist_with_covariance_stamped.hpp>
#include <sensor_msgs/msg/joint_state.hpp>
#include <sensor_msgs/msg/imu.hpp>
#include <nav_msgs/msg/odometry.hpp>

class MessageBridge:
    public gz::sim::System,
    public gz::sim::ISystemConfigure,
    public gz::sim::ISystemPostUpdate
{

public:

    MessageBridge();

    ~MessageBridge() override;


    void Configure(
        const gz::sim::Entity &_entity,
        const std::shared_ptr<const sdf::Element> &_sdf,
        gz::sim::EntityComponentManager &_ecm,
        gz::sim::EventManager &_eventMgr
    ) override;


    void PostUpdate(
        const gz::sim::UpdateInfo &_info,
        const gz::sim::EntityComponentManager &_ecm
    ) override;


private:
    gz::sim::Entity modelEntity_;

    void callback_jointState(const gz::msgs::Model &_msg);
    void callback_imu(const gz::msgs::IMU &_msg);

    std::chrono::steady_clock::duration lastPublishTime_{0};

    rclcpp::executors::SingleThreadedExecutor::SharedPtr executor_;
    std::thread ros_spin_thread_;
    gz::transport::Node gz_node_;

    rclcpp::Node::SharedPtr ros_node_;

    rclcpp::Publisher<geometry_msgs::msg::TwistWithCovarianceStamped>::SharedPtr ros_pub_wheelEncoder_;
    rclcpp::Publisher<sensor_msgs::msg::JointState>::SharedPtr ros_pub_steeringAngle_;
    rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr ros_pub_positionAct_;
    rclcpp::Publisher<sensor_msgs::msg::Imu>::SharedPtr ros_pub_imu_;

    gz::msgs::Model lastJointState_;
    std::mutex jointStateMutex_;

    float leftWheelSpeed_{0};
    float rightWheelSpeed_{0};
    float leftSteeringSpeed_{0};
    float rightSteeringSpeed_{0};
    float leftSteeringPosition_{0};
    float rightSteeringPosition_{0};
};
