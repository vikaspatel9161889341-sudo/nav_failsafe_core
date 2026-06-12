import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy
from px4_msgs.msg import OffboardControlMode, TrajectorySetpoint, VehicleCommand

class AutonomousMissionNode(Node):
    def __init__(self):
        super().__init__('autonomous_mission_node')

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

        # Counter: 10 counts = 1 Second (kyunki loop 10Hz par chal raha hai)
        self.counter = 0
        self.timer = self.create_timer(0.1, self.timer_callback) 

    def timer_callback(self):
        # Land hone tak continuous offboard control signals bhejna zaroori hai
        if self.counter < 220:
            self.publish_offboard_control_mode()

        # ---- STATE MACHINE BASED ON TIME ----
        
        # Step 1: Starting mein Offboard Mode engage aur Arm karein
        if self.counter == 10:
            self.engage_offboard_mode()
            self.arm()

        # Step 2: Takeoff aur 5m height par hover (0 se 10 seconds tak)
        if self.counter >= 0 and self.counter < 120:
            self.publish_trajectory_setpoint(0.0, 0.0, -5.0) # Local coordinates: X=0, Y=0, Z=-5
            if self.counter == 20:
                self.get_logger().info("🚀 Status: Taking off to 5 meters...")

        # Step 3: X-axis par 5 meter aage badhein (10 se 20 seconds tak)
        elif self.counter >= 120 and self.counter < 220:
            self.publish_trajectory_setpoint(5.0, 0.0, -5.0) # X=5 (5m forward), Y=0, Z=-5
            if self.counter == 120:
                self.get_logger().info("⏩ Status: Moving forward by 5 meters...")

        # Step 4: 22 seconds par land command trigger karein
        elif self.counter == 220:
            self.land()
            self.get_logger().info("🛬 Status: Mission complete! Landing the drone...")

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
    node = AutonomousMissionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
