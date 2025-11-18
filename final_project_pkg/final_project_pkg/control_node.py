#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from example_interfaces.msg import String
class ControllerNode(Node):
    def __init__(self):
        super().__init__('controller_node')
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.sign_sub = self.create_subscription(
            String,
            '/traffic_sign',
            self.sign_callback,
            1
        )
        # Trạng thái
        self.current_sign = "NONE"
        self.executing = False
        self.command_start_time = 0.0
        self.last_command = None
        # === THỜI GIAN & TỐC ĐỘ (xe nặng) ===
        self.TURN_DURATION = 1.5
        self.STRAIGHT_DURATION = 3.0
        self.BACK_DURATION = 2.0
        # === THÊM: Thời gian "hạ nhiệt" sau khi rẽ (giải quyết dừng giật) ===
        self.COOLDOWN_TIME = 0.25   # 0.25s là đủ mượt, không cần dừng
        # Timer nhanh hơn một chút → mượt hơn
        self.timer = self.create_timer(0.08, self.publish_cmd_vel)  # 12.5 Hz
        self.get_logger().info("Controller Node khởi động – ĐÃ FIX DỪNG GIẬT SAU RẼ")
    def sign_callback(self, msg):
        sign = msg.data.strip().upper()
        if sign != self.current_sign and not self.executing:
            if sign != "NONE":
                self.current_sign = sign
                self.executing = True
                self.command_start_time = self.get_clock().now().nanoseconds / 1e9
                self.last_command = sign
                self.get_logger().warn(f"THỰC HIỆN: {sign}")
            else:
                self.current_sign = "NONE"
    def publish_cmd_vel(self):
        twist = Twist()
        now = self.get_clock().now().nanoseconds / 1e9
        # =================================================================
        # 1. ĐANG THỰC HIỆN LỆNH
        # =================================================================
        if self.executing:
            elapsed = now - self.command_start_time
            if self.last_command == "TURN RIGHT":
                if elapsed < self.TURN_DURATION:
                    twist.linear.x = 0.15
                    twist.angular.z = -0.8
                else:
                    # → HẾT THỜI GIAN RẼ → CHUYỂN SANG COOLDOWN
                    self.executing = False
                    self.cooldown_end = now + self.COOLDOWN_TIME
                    self.get_logger().info("Rẽ phải xong → chuyển mượt sang đi thẳng")
            elif self.last_command == "TURN LEFT":
                if elapsed < self.TURN_DURATION:
                    twist.linear.x = 0.15
                    twist.angular.z = 0.8
                else:
                    self.executing = False
                    self.cooldown_end = now + self.COOLDOWN_TIME
                    self.get_logger().info("Rẽ trái xong → chuyển mượt sang đi thẳng")
            elif self.last_command == "MOVE STRAIGHT":
                if elapsed < self.STRAIGHT_DURATION:
                    twist.linear.x = 0.25
                    twist.angular.z = 0.0
                else:
                    self.executing = False
                    self.cooldown_end = now + self.COOLDOWN_TIME
            elif self.last_command == "TURN BACK":
                if elapsed < self.BACK_DURATION:
                    twist.linear.x = 0.0
                    twist.angular.z = 1.2
                else:
                    self.executing = False
                    self.cooldown_end = now + self.COOLDOWN_TIME
        # =================================================================
        # 2. ĐANG TRONG GIAI ĐOẠN COOLDOWN (0.25s) → GIỮ ĐI THẲNG NHẸ
        # =================================================================
        elif hasattr(self, 'cooldown_end') and now < self.cooldown_end:
            twist.linear.x = 0.20   # Giữ tốc độ đi thẳng nhẹ
            twist.angular.z = 0.0
        # =================================================================
        # 3. BÌNH THƯỜNG → ĐI THẲNG CHẬM
        # =================================================================
        else:
            twist.linear.x = 0.20
            twist.angular.z = 0.0
            if hasattr(self, 'cooldown_end'):
                del self.cooldown_end  # Dọn dẹp
        # =================================================================
        # GỬI LỆNH (LUÔN GỬI, KHÔNG RETURN SỚM)
        # =================================================================
        self.cmd_vel_pub.publish(twist)
def main(args=None):
    rclpy.init(args=args)
    node = ControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.cmd_vel_pub.publish(Twist())
        node.destroy_node()
        rclpy.shutdown()
if __name__ == '__main__':
    main()