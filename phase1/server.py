import socket
import time
import csv
import logging
import argparse
import os
from typing import Dict, Tuple
from protocol import TinyTelemV1Encoder, TelemetryPacket, MSG_DATA, MSG_HEARTBEAT

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class TelemetryCollector:
    """Server that collects and processes telemetry data with master CSV"""
    
    def __init__(self, host: str, port: int, csv_filename: str = "telemetry.csv", test_name: str = "default", append_mode: bool = False):
        self.host = host
        self.port = port
        self.csv_filename = csv_filename
        self.test_name = test_name
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.settimeout(1.0)
        self.device_states: Dict[int, dict] = {}
        self.packet_buffer = []
        self.master_csv_initialized = False
        
        # Create output directories if they don't exist
        os.makedirs("csvs", exist_ok=True)

        # Initialize individual test CSV file
        try:
            file_exists = os.path.exists(csv_filename)
            mode = 'a' if append_mode and file_exists else 'w'
            
            with open(csv_filename, mode, newline='') as f:
                writer = csv.writer(f)
                # Only write header if creating new file or overwriting
                if mode == 'w' or not file_exists:
                    writer.writerow([
                        'test_name', 'device_id', 'seq', 'timestamp', 'arrival_time',
                        'duplicate_flag', 'gap_flag', 'msg_type', 'readings_count',
                        'checksum_flag', 'checksum_value', 'checksum_valid',
                        'packet_size_bytes', 'sensor_data'  # New columns
                    ])
            logging.info(f"Initialized test CSV logging to {csv_filename} (mode: {mode})")
        except Exception as e:
            logging.error(f"Error initializing CSV: {e}")

        # Initialize master CSV file (appends all tests)
        self.initialize_master_csv()

    def initialize_master_csv(self):
        """Initialize master CSV file that collects all test data"""
        master_file = os.path.join("csvs", "master_telemetry.csv")
        file_exists = os.path.exists(master_file)

        try:
            with open(master_file, 'a', newline='') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow([
                        'test_timestamp', 'test_name', 'device_id', 'seq', 'packet_timestamp', 'arrival_time',
                        'duplicate_flag', 'gap_flag', 'msg_type', 'readings_count',
                        'checksum_flag', 'checksum_value', 'checksum_valid',
                        'packet_size_bytes', 'temperature', 'humidity', 'voltage',  # Individual sensor values
                        'processing_delay_ms', 'network_condition'  # Additional metrics
                    ])
                    logging.info(f"Initialized master CSV: {master_file}")
            self.master_csv_initialized = True
        except Exception as e:
            logging.error(f"Error initializing master CSV: {e}")

    def log_to_master_csv(self, packet: TelemetryPacket, arrival_time: float,
                          duplicate: bool, gap: bool, network_condition: str = "baseline"):
        """Log packet to master CSV with comprehensive data"""
        if not self.master_csv_initialized:
            return

        try:
            test_timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            processing_delay = (arrival_time - packet.timestamp) * 1000  # Convert to milliseconds

            with open(os.path.join("csvs", "master_telemetry.csv"), 'a', newline='') as f:
                writer = csv.writer(f)

                # If it's a data packet with readings, log each reading separately
                if packet.msg_type == MSG_DATA and packet.readings:
                    for reading in packet.readings:
                        writer.writerow([
                            test_timestamp, self.test_name, packet.device_id, packet.sequence,
                            packet.timestamp, arrival_time, int(duplicate), int(gap),
                            packet.msg_type, packet.payload_size, int(packet.checksum_flag),
                            packet.checksum, int(packet.checksum_valid),
                            self.calculate_packet_size(packet),  # Estimated packet size
                            reading.temperature, reading.humidity, reading.voltage,
                            processing_delay, network_condition
                        ])
                else:
                    # For heartbeat or empty data packets
                    writer.writerow([
                        test_timestamp, self.test_name, packet.device_id, packet.sequence,
                        packet.timestamp, arrival_time, int(duplicate), int(gap),
                        packet.msg_type, packet.payload_size, int(packet.checksum_flag),
                        packet.checksum, int(packet.checksum_valid),
                        self.calculate_packet_size(packet),  # Estimated packet size
                        None, None, None,  # No sensor data
                        processing_delay, network_condition
                    ])

        except Exception as e:
            logging.error(f"Error logging to master CSV: {e}")

    def calculate_packet_size(self, packet: TelemetryPacket) -> int:
        """Calculate estimated packet size in bytes"""
        header_size = 14  # 12 header + 2 checksum
        readings_size = len(packet.readings) * 12  # 12 bytes per reading
        return header_size + readings_size

    def get_sensor_data_string(self, packet: TelemetryPacket) -> str:
        """Convert sensor readings to readable string"""
        if not packet.readings:
            return "NO_DATA"

        readings_str = []
        for i, reading in enumerate(packet.readings):
            readings_str.append(f"R{i + 1}:T{reading.temperature:.1f}H{reading.humidity:.1f}V{reading.voltage:.1f}")

        return "|".join(readings_str)

    def log_packet(self, packet: TelemetryPacket, arrival_time: float,
                   duplicate: bool, gap: bool, network_condition: str = "baseline"):
        """Log packet to both test CSV and master CSV"""
        try:
            # Log to individual test CSV
            with open(self.csv_filename, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    self.test_name, packet.device_id, packet.sequence,
                    packet.timestamp, arrival_time, int(duplicate), int(gap),
                    packet.msg_type, packet.payload_size, int(packet.checksum_flag),
                    packet.checksum, int(packet.checksum_valid),
                    self.calculate_packet_size(packet),
                    self.get_sensor_data_string(packet)
                ])

            # Log to master CSV
            self.log_to_master_csv(packet, arrival_time, duplicate, gap, network_condition)

        except Exception as e:
            logging.error(f"Error logging packet: {e}")

    def update_device_state(self, device_id: int, sequence: int, timestamp: int) -> Tuple[bool, bool]:
        """Update device state and check for duplicates/gaps"""
        duplicate = False
        gap = False

        if device_id not in self.device_states:
            self.device_states[device_id] = {'last_sequence': sequence, 'last_timestamp': timestamp}
        else:
            state = self.device_states[device_id]

            # Check for duplicate
            if sequence == state['last_sequence']:
                duplicate = True
            # Check for gap (account for sequence wrap-around)
            elif (sequence > state['last_sequence'] + 1) and not (state['last_sequence'] > 65000 and sequence < 1000):
                gap = True

            # Update state
            state['last_sequence'] = sequence
            state['last_timestamp'] = timestamp

        return duplicate, gap

    def reorder_by_timestamp(self):
        """Reorder buffered packets by timestamp"""
        if not self.packet_buffer:
            return

        self.packet_buffer.sort(key=lambda p: p.timestamp)
        logging.info(f"Reordered {len(self.packet_buffer)} packets by timestamp")

        # Process and clear buffer
        for packet in self.packet_buffer:
            self.process_packet_ordered(packet)
        self.packet_buffer.clear()

    def process_packet_ordered(self, packet: TelemetryPacket):
        """Process a single packet (for ordered processing)"""
        checksum_status = "VALID" if packet.checksum_valid else "INVALID"

        if packet.msg_type == MSG_DATA:
            if packet.readings:
                first_reading = packet.readings[0]
                logging.info(f"Processing data: device={packet.device_id}, "
                             f"readings={len(packet.readings)}, temp={first_reading.temperature:.2f}C, "
                             f"checksum={checksum_status}")
        else:
            logging.info(f"Processing heartbeat: device={packet.device_id}, "
                         f"seq={packet.sequence}, checksum={checksum_status}")

    def start(self, network_condition: str = "baseline"):
        """Start the telemetry collector server"""
        try:
            self.socket.bind((self.host, self.port))
            logging.info(f"Telemetry collector started on {self.host}:{self.port}")
            logging.info(f"Test name: {self.test_name}, Network condition: {network_condition}")
            logging.info("Waiting for incoming packets...")

            packet_count = 0
            reorder_interval = 10

            while True:
                try:
                    data, addr = self.socket.recvfrom(212)
                    arrival_time = time.time()
                    packet_count += 1

                    # Parse packet
                    packet = TinyTelemV1Encoder.parse_packet(data)
                    if not packet:
                        logging.warning(f"Failed to parse packet from {addr}")
                        continue

                    # Update device state and detect issues
                    duplicate, gap = self.update_device_state(
                        packet.device_id, packet.sequence, packet.timestamp)

                    # Log packet with network condition
                    self.log_packet(packet, arrival_time, duplicate, gap, network_condition)

                    # Buffer for reordering
                    self.packet_buffer.append(packet)

                    # Log reception with checksum status
                    checksum_status = "✓" if packet.checksum_valid else "✗"
                    checksum_enabled = "ON" if packet.checksum_flag else "OFF"

                    log_msg = (f"Received: dev={packet.device_id}, seq={packet.sequence}, "
                               f"type={'DATA' if packet.msg_type == MSG_DATA else 'HEARTBEAT'}, "
                               f"readings={packet.payload_size}, checksum={checksum_enabled} {checksum_status}")

                    if duplicate:
                        log_msg += " [DUPLICATE]"
                        logging.warning(log_msg)
                    elif gap:
                        log_msg += " [GAP DETECTED]"
                        logging.warning(log_msg)
                    elif not packet.checksum_valid:
                        log_msg += " [CHECKSUM ERROR]"
                        logging.error(log_msg)
                    else:
                        logging.info(log_msg)

                    # Periodic reordering
                    if len(self.packet_buffer) >= reorder_interval:
                        self.reorder_by_timestamp()

                except socket.timeout:
                    continue
                except Exception as e:
                    logging.error(f"Error receiving packet: {e}")
                    continue

        except KeyboardInterrupt:
            logging.info("Server stopped by user")
        except Exception as e:
            logging.error(f"Server error: {e}")
        finally:
            if self.packet_buffer:
                self.reorder_by_timestamp()
            self.socket.close()
            logging.info(f"Server shutdown complete. Processed {packet_count} packets.")


def main():
    parser = argparse.ArgumentParser(description='TinyTelemV1 Telemetry Collector Server')
    parser.add_argument('--host', default='localhost', help='Server hostname')
    parser.add_argument('--port', type=int, default=8888, help='Server port')
    parser.add_argument('--csv', default='telemetry.csv', help='CSV output filename')
    parser.add_argument('--test-name', default='default_test', help='Test identifier name')
    parser.add_argument('--network-condition', default='baseline',
                        help='Network condition (baseline, loss_5percent, delay_jitter)')
    parser.add_argument('--append', action='store_true', help='Append to existing CSV instead of overwriting')

    args = parser.parse_args()

    server = TelemetryCollector(args.host, args.port, args.csv, args.test_name, args.append)
    server.start(args.network_condition)


if __name__ == "__main__":
    main()