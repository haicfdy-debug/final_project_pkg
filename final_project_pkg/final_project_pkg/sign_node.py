#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from example_interfaces.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np
import imutils
from imutils.perspective import four_point_transform
class SignDetectionNode(Node):
    def __init__(self):
        super().__init__("sign_detection_node")
        self.bridge = CvBridge()
        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',
            self.image_callback,
            10
        )
        self.publisher_ = self.create_publisher(String, '/traffic_sign', 10)
        self.get_logger().info("Sign Detection Node started.")
    # =============================
    #  CALLBACK – RECEIVE CAMERA FRAME
    # =============================
    def image_callback(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        # Run your detection logic
        detected_sign = self.findTrafficSign(frame)
        # Publish result
        out = String()
        out.data = detected_sign if detected_sign else "NONE"
        self.publisher_.publish(out)
    # =============================
    #  YOUR ORIGINAL CODE (kept 100%)
    # =============================
    def findTrafficSign(self, frame):
        lower_blue = np.array([85,100,70])
        upper_blue = np.array([115,255,255])
        frame = imutils.resize(frame, width=500)
        frameArea = frame.shape[0]*frame.shape[1]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        kernel = np.ones((3,3),np.uint8)
        mask = cv2.inRange(hsv, lower_blue, upper_blue)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        cnts = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
        largestArea = 0
        largestRect = None
        if len(cnts) > 0:
            for cnt in cnts:
                rect = cv2.minAreaRect(cnt)
                box = cv2.boxPoints(rect)
                box = np.int0(box)
                sideOne = np.linalg.norm(box[0]-box[1])
                sideTwo = np.linalg.norm(box[0]-box[3])
                area = sideOne * sideTwo
                if area > largestArea:
                    largestArea = area
                    largestRect = box
        if largestArea > frameArea * 0.02:
            warped = four_point_transform(mask, [largestRect][0])
            detected = self.identifyTrafficSign(warped)
            cv2.putText(frame, str(detected), tuple(largestRect[0]),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,255,0), 2)
            cv2.imshow("Original", frame)
            cv2.imshow("Warped", cv2.bitwise_not(warped))
            cv2.waitKey(1)
            return detected
        cv2.imshow("Original", frame)
        cv2.waitKey(1)
        return None
    def identifyTrafficSign(self, image):
        SIGNS_LOOKUP = {
            (1, 0, 0, 1): 'Turn Right',
            (0, 0, 1, 1): 'Turn Left',
            (0, 1, 0, 1): 'Move Straight',
            (1, 0, 1, 1): 'Turn Back',
        }
        THRESHOLD = 150
        image = cv2.bitwise_not(image)
        (subHeight, subWidth) = np.divide(image.shape, 10)
        subHeight = int(subHeight)
        subWidth = int(subWidth)
        leftBlock = image[4*subHeight:9*subHeight, subWidth:3*subWidth]
        centerBlock = image[4*subHeight:9*subHeight, 4*subWidth:6*subWidth]
        rightBlock = image[4*subHeight:9*subHeight, 7*subWidth:9*subWidth]
        topBlock = image[2*subHeight:4*subHeight, 3*subWidth:7*subWidth]
        leftFraction = np.sum(leftBlock)/(leftBlock.shape[0]*leftBlock.shape[1])
        centerFraction = np.sum(centerBlock)/(centerBlock.shape[0]*centerBlock.shape[1])
        rightFraction = np.sum(rightBlock)/(rightBlock.shape[0]*rightBlock.shape[1])
        topFraction = np.sum(topBlock)/(topBlock.shape[0]*topBlock.shape[1])
        segments = (
            1 if leftFraction > THRESHOLD else 0,
            1 if centerFraction > THRESHOLD else 0,
            1 if rightFraction > THRESHOLD else 0,
            1 if topFraction > THRESHOLD else 0
        )
        if segments in SIGNS_LOOKUP:
            return SIGNS_LOOKUP[segments]
        else:
            return None
def main(args=None):
    rclpy.init(args=args)
    node = SignDetectionNode()
    rclpy.spin(node)
    rclpy.shutdown()
if __name__ == "__main__":
    main()