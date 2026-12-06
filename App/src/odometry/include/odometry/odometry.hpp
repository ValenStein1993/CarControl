/*
 * odometry.hpp
 *
 *  Created on: 27.07.2026
 *      Author: valen
 */

#pragma once

#define EKF_N 4 // state dimension, x = {x, y, v, phi};
#define EKF_M 1 // measurement dimension, z = {v};
#define EKF_U 2 // input dimension, u = {a, gyro_z};

#include "tinyekf.h"
#include <memory>

#include <rclcpp/rclcpp.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <tf2_ros/buffer.h>
#include <tf2_ros/transform_listener.h>
#include <tf2/LinearMath/Transform.hpp>
#include <sensor_msgs/msg/imu.hpp>
#include <geometry_msgs/msg/twist_stamped.hpp>
#include <geometry_msgs/msg/twist_with_covariance_stamped.hpp>
#include <optional>

#include "common/datatypes.hpp"
#include "common/basenode.hpp"

#include "tf2_ros/transform_broadcaster.hpp"


constexpr float ignoredMeasurementVariance = 1e12f;
constexpr float stddev_modelPos = 0.001f;
constexpr float stddev_modelOrntn = 1 * 3.141 / 180;


struct VehicleStateSpace {
	ekf_t ekf; // ekf state variables
	float u[EKF_U]; // input variables
	float z[EKF_M]; // output variables
	float fx[EKF_N]; // model equations
	float hx[EKF_M]; // measurement equations
	float F[EKF_N*EKF_N]; // model jacobian
	float H[EKF_M*EKF_N]; // measurement jacobian
	float Q[EKF_N*EKF_N]; // model covariance
	float R[EKF_M*EKF_M]; // measurement covariance
};


class Odometry : public BaseNode {
  public:
    Odometry();
	VehicleStateSpace stateSpace_{};

	void initStateSpace();
	void updateStateSpaceOdom();

  private:
	std::optional<tf2::Transform> rear_to_chassis_;

  	rclcpp::Time lastTimestamp_{};
	geometry_msgs::msg::TwistStamped::SharedPtr lastMotionControl_;
	geometry_msgs::msg::TwistWithCovarianceStamped::SharedPtr lastWheelEncoder_;
	sensor_msgs::msg::Imu::SharedPtr lastImu_;

  	rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr pub_odomEkf_{};
	
	std::unique_ptr<tf2_ros::TransformBroadcaster> tf_broadcaster_;
	std::unique_ptr<tf2_ros::Buffer> tf_buffer_;
    std::shared_ptr<tf2_ros::TransformListener> tf_listener_;

	rclcpp::Subscription<sensor_msgs::msg::Imu>::SharedPtr sub_imu_{};
	rclcpp::Subscription<geometry_msgs::msg::TwistWithCovarianceStamped>::SharedPtr sub_wheelencoder_{};
	rclcpp::Subscription<geometry_msgs::msg::TwistStamped>::SharedPtr sub_motionControl_{};

	void callback_imu(const sensor_msgs::msg::Imu::SharedPtr msg);
	void callback_wheelencoder(const geometry_msgs::msg::TwistWithCovarianceStamped::SharedPtr msg);
    void callback_motionControl(const geometry_msgs::msg::TwistStamped::SharedPtr msg);
	void publish_odom();




};
