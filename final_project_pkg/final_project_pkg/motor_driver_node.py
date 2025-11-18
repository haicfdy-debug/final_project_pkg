#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motor_driver_node.py
ROS2 Node: Subscribe /cmd_vel → Tính PWM → Gửi Arduino Mega qua Serial
Tương thích hoàn toàn với controller_node (cmd_vel: linear.x ~0.2, angular.z ~±0.😎
"""
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
import threading
import time
try:
    import serial
    from serial import SerialException
except ImportError:
    serial = None
    SerialException = Exception
def constrain(val, low, high):
    """Giới hạn giá trị val trong khoảng [low, high]"""
    if val is None:
        return 0
    return max(low, min(high, val))
class SerialMotorInterface:
    """Quản lý kết nối Serial tới Arduino, tự reconnect"""
    def __init__(self, port='/dev/ttyACM0', baudrate=115200, reconnect_interval=2.0, logger=None):
        self.port = port
        self.baudrate = baudrate
        self.reconnect_interval = reconnect_interval
        self.logger = logger
        self._serial = None
        self._lock = threading.Lock()
        self._last_connect_attempt = 0.0
    def is_open(self):
        return self._serial is not None and getattr(self._serial, 'is_open', True)
    def _try_open(self):
        now = time.time()
        if self.is_open():
            return True
        if now - self._last_connect_attempt < self.reconnect_interval:
            return False
        self._last_connect_attempt = now
        if serial is None:
            if self.logger:
                self.logger.error("pyserial chưa cài. Chạy: pip install pyserial")
            return False
        try:
            if self.logger:
                self.logger.info(f"Đang kết nối Serial {self.port} @ {self.baudrate}...")
            ser = serial.Serial(self.port, self.baudrate, timeout=0.5)
            time.sleep(0.1)
            with self._lock:
                self._serial = ser
            if self.logger:
                self.logger.info(f"Kết nối Serial thành công: {self.port}")
            return True
        except SerialException as e:
            if self.logger:
                self.logger.warn(f"Không mở được {self.port}: {e}")
            with self._lock:
                self._serial = None
            return False
    def send(self, s: str):
        if not s.endswith('\n'):
            s += '\n'
        try:
            if not self.is_open():
                if not self._try_open():
                    return False
            with self._lock:
                if not self._serial:
                    return False
                self._serial.write(s.encode('utf-8'))
                try:
                    self._serial.flush()
                except:
                    pass
            if self.logger:
                self.logger.debug(f"Gửi: {s.strip()}")
            return True
        except Exception as e:
            if self.logger:
                self.logger.warn(f"Lỗi gửi Serial: {e}")
            with self._lock:
                try:
                    if self._serial:
                        self._serial.close()
                except:
                    pass
                self._serial = None
            return False
    def close(self):
        with self._lock:
            if self._serial:
                try:
                    self._serial.close()
                except:
                    pass
                self._serial = None
        if self.logger:
            self.logger.info("Đã đóng cổng Serial.")
class MotorDriverNode(Node):
    def __init__(self):
        super().__init__('motor_driver_node')  # ← Tên node đúng với launch
        # === THAM SỐ (có thể override bằng launch file) ===
        self.declare_parameter('serial_port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('wheel_separation', 0.25)     # mét
        self.declare_parameter('pwm_scale', 850.0)           # ← TỐI ƯU: 0.3 m/s → ~255 PWM
        self.declare_parameter('pwm_min', -255)
        self.declare_parameter('pwm_max', 255)
        self.declare_parameter('reconnect_interval', 2.0)
        serial_port = self.get_parameter('serial_port').value
        baudrate = self.get_parameter('baudrate').value
        self.wheel_separation = float(self.get_parameter('wheel_separation').value)
        self.pwm_scale = float(self.get_parameter('pwm_scale').value)
        self.pwm_min = int(self.get_parameter('pwm_min').value)
        self.pwm_max = int(self.get_parameter('pwm_max').value)
        reconnect_interval = float(self.get_parameter('reconnect_interval').value)
        self.get_logger().info(
            f"MotorDriverNode khởi động | Port: {serial_port} | Baud: {baudrate} | "
            f"WheelSep: {self.wheel_separation}m | PWM Scale: {self.pwm_scale}"
        )
        # === KẾT NỐI SERIAL ===
        self.serial_iface = SerialMotorInterface(
            port=serial_port,
            baudrate=baudrate,
            reconnect_interval=reconnect_interval,
            logger=self.get_logger()
        )
        # === SUBSCRIBE /cmd_vel ===
        self.sub = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            10
        )
        # === KIỂM TRA KẾT NỐI ĐỊNH KỲ ===
        self.create_timer(max(0.1, reconnect_interval), self._check_connection)
        self._last_sent = None
    def _check_connection(self):
        if not self.serial_iface.is_open():
            self.serial_iface._try_open()
    def cmd_vel_callback(self, msg: Twist):
        v = msg.linear.x
        w = msg.angular.z
        # Mô hình vi sai
        v_left = v - (w * self.wheel_separation / 2.0)
        v_right = v + (w * self.wheel_separation / 2.0)
        # Chuyển vận tốc → PWM
        pwm_left = int(constrain(v_left * self.pwm_scale, self.pwm_min, self.pwm_max))
        pwm_right = int(constrain(v_right * self.pwm_scale, self.pwm_min, self.pwm_max))
        cmd = f"L:{pwm_left},R:{pwm_right}"
        # Chỉ gửi nếu có thay đổi hoặc Serial chưa mở
        if cmd != self._last_sent or not self.serial_iface.is_open():
            if self.serial_iface.send(cmd):
                self.get_logger().info(f"→ {cmd}")
                self._last_sent = cmd
            else:
                self.get_logger().warn(f"Gửi thất bại: {cmd}")
        else:
            self.get_logger().debug(f"Bỏ qua (trùng): {cmd}")
    def send_stop(self):
        cmd = "L:0,R:0"
        if self.serial_iface.send(cmd):
            self.get_logger().info("DỪNG ĐỘNG CƠ")
        else:
            self.get_logger().warn("Không gửi được lệnh dừng")
    def destroy_node(self):
        self.send_stop()
        self.serial_iface.close()
        super().destroy_node()
def main(args=None):
    rclpy.init(args=args)
    node = MotorDriverNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
if __name__ == '__main__':
    main()