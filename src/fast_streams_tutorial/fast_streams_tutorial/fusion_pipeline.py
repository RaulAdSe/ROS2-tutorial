#!/usr/bin/env python3
"""
Exercise 5: Fusion Pipeline

The complete synchronous pipeline that chains 3 services in ONE callback:
    receive → validate → process → enrich → publish

Like a waiter visiting 3 kitchens in order, waiting at each one.
"""
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from std_msgs.msg import Int32
from example_interfaces.srv import AddTwoInts


class FusionPipeline(Node):
    def __init__(self):
        super().__init__('fusion_pipeline')

        # =============================================================
        # CALLBACK GROUPS: Each "waiter" needs their own group
        # =============================================================
        self.sub_group = MutuallyExclusiveCallbackGroup()       # Waiter 1: takes orders
        self.validate_group = MutuallyExclusiveCallbackGroup()  # Waiter 2: Kitchen A
        self.process_group = MutuallyExclusiveCallbackGroup()   # Waiter 3: Kitchen B
        self.enrich_group = MutuallyExclusiveCallbackGroup()    # Waiter 4: Kitchen C

        # =============================================================
        # SUBSCRIBER: Receives sensor data
        # =============================================================
        self.subscription = self.create_subscription(
            Int32,
            'sensor_data',
            self.fusion_callback,
            10,
            callback_group=self.sub_group
        )

        # =============================================================
        # SERVICE CLIENTS: Each in its own callback group
        # =============================================================
        self.validate_client = self.create_client(
            AddTwoInts, 'validate',
            callback_group=self.validate_group
        )
        self.process_client = self.create_client(
            AddTwoInts, 'process',
            callback_group=self.process_group
        )
        self.enrich_client = self.create_client(
            AddTwoInts, 'enrich',
            callback_group=self.enrich_group
        )

        # =============================================================
        # PUBLISHER: Sends fused result
        # =============================================================
        self.publisher = self.create_publisher(Int32, 'fused_output', 10)

        # Wait for all services
        self.get_logger().info('Waiting for services...')
        self.validate_client.wait_for_service()
        self.process_client.wait_for_service()
        self.enrich_client.wait_for_service()
        self.get_logger().info('Fusion Pipeline ready!')

    # =================================================================
    # THE SINGLE CALLBACK - All logic here, synchronous, readable
    # =================================================================
    def fusion_callback(self, msg):
        """
        Complete pipeline in ONE callback:
        receive → validate → process → enrich → publish
        """
        raw_value = msg.data
        self.get_logger().info(f'═══════════════════════════════════')
        self.get_logger().info(f'[1. RECEIVE] Sensor data: {raw_value}')

        # -------------------------------------------------------------
        # STEP 2: Validate (Kitchen A) - BLOCKING
        # -------------------------------------------------------------
        req = AddTwoInts.Request()
        req.a = raw_value

        self.get_logger().info(f'[2. VALIDATE] Calling Kitchen A...')
        validated = self.validate_client.call(req)

        if validated.sum == -1:
            self.get_logger().warn(f'[2. VALIDATE] REJECTED - stopping pipeline')
            return  # Stop here if invalid

        self.get_logger().info(f'[2. VALIDATE] Passed: {validated.sum}')

        # -------------------------------------------------------------
        # STEP 3: Process (Kitchen B) - BLOCKING
        # -------------------------------------------------------------
        req.a = validated.sum

        self.get_logger().info(f'[3. PROCESS] Calling Kitchen B...')
        processed = self.process_client.call(req)
        self.get_logger().info(f'[3. PROCESS] Result: {processed.sum}')

        # -------------------------------------------------------------
        # STEP 4: Enrich (Kitchen C) - BLOCKING
        # -------------------------------------------------------------
        req.a = processed.sum

        self.get_logger().info(f'[4. ENRICH] Calling Kitchen C...')
        enriched = self.enrich_client.call(req)
        self.get_logger().info(f'[4. ENRICH] Result: {enriched.sum}')

        # -------------------------------------------------------------
        # STEP 5: Publish final result
        # -------------------------------------------------------------
        result = Int32()
        result.data = enriched.sum
        self.publisher.publish(result)

        self.get_logger().info(f'[5. PUBLISH] Final output: {enriched.sum}')
        self.get_logger().info(f'    Pipeline: {raw_value} → validate → ×2 → +100 → {enriched.sum}')


def main(args=None):
    rclpy.init(args=args)
    node = FusionPipeline()

    # MultiThreadedExecutor required for blocking service calls
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
