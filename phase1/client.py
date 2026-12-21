import socket
import time
import random
import logging
import argparse
from typing import List
from protocol import TinyTelemV1Encoder, SensorReading, MSG_DATA, MSG_HEARTBEAT

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class IoTSensorClient:
    """IoT Sensor client that sends telemetry data"""

    def __init__(self, device_id: int, server_host: str, server_port: int):
        self.device_id = device_id
        self.server_host = server_host
        self.server_port = server_port
        self.sequence = 0
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(1.0)  # Add timeout to prevent hanging
        self.batch_buffer: List[SensorReading] = []
        logging.info(f"Initialized sensor client: device_id={device_id}, server={server_host}:{server_port}")

    def generate_sensor_data(self) -> SensorReading:
        """Generate simulated sensor data"""
        return SensorReading(
            temperature=round(20.0 + random.uniform(-5, 5), 2),
            humidity=round(50.0 + random.uniform(-20, 20), 2),
            voltage=round(3.3 + random.uniform(-0.5, 0.5), 2)
        )

    def send_heartbeat(self):
        """Send heartbeat message"""
        try:
            packet = TinyTelemV1Encoder.create_packet(
                self.device_id, self.sequence, MSG_HEARTBEAT, [])
            self.socket.sendto(packet, (self.server_host, self.server_port))
            logging.info(f"Sent heartbeat seq={self.sequence}")
            self.sequence = (self.sequence + 1) % 65536  # Wrap around at 16-bit limit
        except Exception as e:
            logging.error(f"Error sending heartbeat: {e}")

    def send_data(self, readings: List[SensorReading]):
        """Send sensor data"""
        if not readings:
            return

        try:
            packet = TinyTelemV1Encoder.create_packet(
                self.device_id, self.sequence, MSG_DATA, readings)

            # Calculate packet size for logging
            packet_size = len(packet)
            self.socket.sendto(packet, (self.server_host, self.server_port))

            logging.info(f"Sent data seq={self.sequence}, readings={len(readings)}, packet_size={packet_size} bytes")
            self.sequence = (self.sequence + 1) % 65536  # Wrap around at 16-bit limit
        except Exception as e:
            logging.error(f"Error sending data: {e}")

    def batch_and_send(self, reading: SensorReading, batch_size: int = 8):
        """Batch readings and send when batch is full"""
        self.batch_buffer.append(reading)
        if len(self.batch_buffer) >= batch_size:
            self.send_data(self.batch_buffer)
            self.batch_buffer = []

    def run(self, interval: int, duration: int = 0, use_batching: bool = False, batch_size: int = 8):
        """Main client loop"""
        heartbeat_counter = 0
        heartbeat_interval = 5  # Send heartbeat every 5 cycles
        start_time = time.time()
        packet_count = 0

        logging.info(
            f"Starting client: interval={interval}s, duration={duration}s, batching={use_batching}, batch_size={batch_size}")

        try:
            while True:
                # Check if we've reached the duration limit
                if duration > 0 and (time.time() - start_time) >= duration:
                    logging.info(f"Duration limit reached ({duration}s), stopping client")
                    break

                if use_batching:
                    reading = self.generate_sensor_data()
                    self.batch_and_send(reading, batch_size)
                else:
                    # Send single reading
                    reading = self.generate_sensor_data()
                    self.send_data([reading])

                packet_count += 1
                heartbeat_counter += 1

                # Send heartbeat periodically
                if heartbeat_counter >= heartbeat_interval:
                    self.send_heartbeat()
                    heartbeat_counter = 0
                    packet_count += 1

                time.sleep(interval)

        except KeyboardInterrupt:
            logging.info("Client stopped by user")
        except Exception as e:
            logging.error(f"Client error: {e}")
        finally:
            # Send any remaining batched readings
            if self.batch_buffer:
                self.send_data(self.batch_buffer)
                logging.info("Sent remaining batched readings")

            self.socket.close()
            logging.info(f"Client shutdown complete. Sent {packet_count} packets.")


def main():
    parser = argparse.ArgumentParser(description='TinyTelemV1 IoT Sensor Client')
    parser.add_argument('--device-id', type=int, default=1001, help='Device ID')
    parser.add_argument('--host', default='localhost', help='Server hostname')
    parser.add_argument('--port', type=int, default=8888, help='Server port')
    parser.add_argument('--interval', type=int, default=1, help='Reporting interval in seconds')
    parser.add_argument('--duration', type=int, default=0, help='Run duration in seconds (0 = forever)')
    parser.add_argument('--batch-size', type=int, default=8, help='Batch size for readings')
    parser.add_argument('--no-batching', action='store_true', help='Disable batching')

    args = parser.parse_args()

    client = IoTSensorClient(args.device_id, args.host, args.port)
    client.run(
        interval=args.interval,
        duration=args.duration,
        use_batching=not args.no_batching,
        batch_size=args.batch_size
    )


if __name__ == "__main__":
    main()