import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSHistoryPolicy
# PX4 ke local position message ko import kar rahe hain
from px4_msgs.msg import VehicleLocalPosition

class LocalPositionSubscriberNode(Node):
    def __init__(self):
        super().__init__('local_position_subscriber_node')

        # PX4 telemetry data hamesha BEST_EFFORT QoS use karta hai
        qos_profile = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            history=QoSHistoryPolicy.KEEP_LAST,
            depth=1
        )

        # Subscriber: Hum '/fmu/out/vehicle_local_position' topic ko sunenge
        self.subscription = self.create_subscription(
            VehicleLocalPosition,
            '/fmu/out/vehicle_local_position',
            self.position_callback,
            qos_profile
        )
        
        self.get_logger().info("🛰️ Telemetry Reader Started! Waiting for drone data...")

    def position_callback(self, msg):
        # NED Coordinate system: 
        # X = Forward, Y = Right, Z = Down (isiliye altitude check karne ke liye -msg.z karenge)
        x = msg.x
        y = msg.y
        z = msg.z
        altitude = -z # Z negative matlab drone upar hai

        # Real-time coordinates ko terminal par print karna
        self.get_logger().info(f"📍 Current Position -> X: {x:.2f}m | Y: {y:.2f}m | Z (NED): {z:.2f}m | Altitude: {altitude:.2f}m")

def main(args=None):
    rclpy.init(args=args)
    node = LocalPositionSubscriberNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
