import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy
from px4_msgs.msg import OffboardControlMode, TrajectorySetpoint, VehicleCommand

class AutonomousSquareNode(Node):
    def __init__(self):
        super().__init__('autonomous_square_node')

        # ROS 2 Humble QoS Profile
        qos_profile = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=1
        )

        # Publishers
        self.offboard_control_mode_publisher = self.create_publisher(OffboardControlMode, '/fmu/in/offboard_control_mode', qos_profile)
        self.trajectory_setpoint_publisher = self.create_publisher(TrajectorySetpoint, '/fmu/in/trajectory_setpoint', qos_profile)
        self.vehicle_command_publisher = self.create_publisher(VehicleCommand, '/fmu/in/vehicle_command', qos_profile)

        # Counter (10 counts = 1 Second)
        self.counter = 0
        self.timer = self.create_timer(0.1, self.timer_callback) # 10Hz Loop

    def timer_callback(self):
        # Land hone tak continuous control modes bhejna zaroori hai (500 counts = 50 seconds)
        if self.counter < 500:
            self.publish_offboard_control_mode()

        # ---- SQUARE STATE MACHINE ----

        # 0. Starting mein Arm aur Offboard engage karein
        if self.counter == 10:
            self.engage_offboard_mode()
            self.arm()

        # 1. Takeoff to 5 meters (0 to 10 Seconds)
        if self.counter >= 0 and self.counter < 100:
            self.publish_trajectory_setpoint(0.0, 0.0, -5.0)
            if self.counter == 20:
                self.get_logger().info("🚀 Step 1: Taking off to 5 meters...")

        # 2. Move Forward 5m (10 to 20 Seconds)
        elif self.counter >= 100 and self.counter < 200:
            self.publish_trajectory_setpoint(5.0, 0.0, -5.0)
            if self.counter == 100:
                self.get_logger().info("⏩ Step 2: Moving FORWARD by 5 meters...")

        # 3. Move Right 5m (20 to 30 Seconds)
        elif self.counter >= 200 and self.counter < 300:
            self.publish_trajectory_setpoint(5.0, 5.0, -5.0)
            if self.counter == 200:
                self.get_logger().info("👉 Step 3: Turning RIGHT by 5 meters...")

        # 4. Move Backward 5m (30 to 40 Seconds)
        elif self.counter >= 300 and self.counter < 400:
            self.publish_trajectory_setpoint(0.0, 5.0, -5.0)
            if self.counter == 300:
                self.get_logger().info("⏪ Step 4: Moving BACKWARD by 5 meters...")

        # 5. Move Left back to Start (40 to 50 Seconds)
        elif self.counter >= 400 and self.counter < 500:
            self.publish_trajectory_setpoint(0.0, 0.0, -5.0)
            if self.counter == 400:
                self.get_logger().info("👈 Step 5: Returning LEFT to starting point...")

        # 6. Land (At 50 Seconds)
        elif self.counter == 500:
            self.land()
            self.get_logger().info("🛬 Step 6: Square complete! Landing safely...")

        self.counter += 1

    def arm(self):
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_COMPONENT_ARM_DISARM, 1.0)
        self.get_logger().info("Arm command sent!")

    def engage_offboard_mode(self):
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_DO_SET_MODE, 1.0, 6.0)
        self.get_logger().info("Switching to Offboard Mode!")

    def land(self):
        self.publish_vehicle_command(VehicleCommand.VEHICLE_CMD_NAV_LAND)

    def publish_offboard_control_mode(self):
        msg = OffboardControlMode()
        msg.position = True
        msg.velocity = False
        msg.acceleration = False
        msg.attitude = False
        msg.body_rate = False
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.offboard_control_mode_publisher.publish(msg)

    def publish_trajectory_setpoint(self, x, y, z):
        msg = TrajectorySetpoint()
        msg.position = [x, y, z]
        msg.yaw = 0.0
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.trajectory_setpoint_publisher.publish(msg)

    def publish_vehicle_command(self, command, param1=0.0, param2=0.0):
        msg = VehicleCommand()
        msg.command = command
        msg.param1 = param1
        msg.param2 = param2
        msg.target_system = 1
        msg.target_component = 1
        msg.source_system = 1
        msg.source_component = 1
        msg.from_external = True
        msg.timestamp = int(self.get_clock().now().nanoseconds / 1000)
        self.vehicle_command_publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = AutonomousSquareNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
