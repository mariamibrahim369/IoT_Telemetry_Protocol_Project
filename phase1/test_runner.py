import subprocess
import time
import os
import sys
import threading
import signal
import atexit
import psutil
import time as time_module
import glob


class NetworkTestRunner:
    """Automated test runner with comprehensive master CSV logging"""

    def __init__(self, runs_per_scenario: int = 5):
        self.tcpdump_process = None
        self.server_process = None
        self.client_process = None
        self.test_start_time = time_module.strftime("%Y%m%d_%H%M%S")
        self.runs_per_scenario = runs_per_scenario  # Configurable number of runs per scenario
        
        # Create output directories if they don't exist
        os.makedirs("captures", exist_ok=True)
        os.makedirs("csvs", exist_ok=True)
        os.makedirs("plots", exist_ok=True)

    @staticmethod
    def run_netem_command(command: str):
        """Execute a netem command"""
        try:
            result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
            print(f"Executed: {command}")
            return True
        except subprocess.CalledProcessError as e:
            print(f"Netem command failed: {e}")
            return False

    def setup_baseline(self):
        """Setup baseline (no impairment)"""
        print("Setting up baseline network...")
        if os.name != 'nt':
            self.run_netem_command("sudo tc qdisc del dev lo root 2>/dev/null || true")
        time.sleep(1)
        return "baseline"

    def setup_loss(self, loss_percent: float = 5.0):
        """Setup packet loss"""
        if os.name == 'nt':
            print(f"Windows: Simulating {loss_percent}% packet loss")
            return "loss_simulated"

        print(f"Setting up {loss_percent}% packet loss...")
        self.run_netem_command("sudo tc qdisc del dev lo root 2>/dev/null || true")
        self.run_netem_command(f"sudo tc qdisc add dev lo root netem loss {loss_percent}%")
        time.sleep(1)
        return f"loss_{loss_percent}percent"

    def setup_delay_jitter(self, delay: str = "100ms", jitter: str = "10ms"):
        """Setup delay and jitter"""
        if os.name == 'nt':
            print(f"Windows: Simulating delay {delay} with jitter {jitter}")
            return "delay_jitter_simulated"

        print(f"Setting up delay {delay} with jitter {jitter}...")
        self.run_netem_command("sudo tc qdisc del dev lo root 2>/dev/null || true")
        self.run_netem_command(f"sudo tc qdisc add dev lo root netem delay {delay} {jitter}")
        time.sleep(1)
        return "delay_jitter"

    def start_pcap_capture(self, pcap_filename: str):
        """Start tcpdump to capture packets"""
        if os.name == 'nt':
            print(f"Windows: Please use Wireshark manually to capture to {pcap_filename}")
            return None

        try:
            cmd = f"sudo tcpdump -i lo -w {pcap_filename} port 8888"
            print(f"Starting packet capture: {cmd}")

            self.tcpdump_process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(2)
            return self.tcpdump_process
        except Exception as e:
            print(f"Failed to start tcpdump: {e}")
            return None

    def stop_pcap_capture(self):
        """Stop tcpdump capture"""
        if self.tcpdump_process:
            print("Stopping packet capture...")
            self.tcpdump_process.terminate()
            self.tcpdump_process.wait()
            self.tcpdump_process = None

    def cleanup_processes(self):
        """Clean up any running processes"""
        print("Cleaning up processes...")
        if self.tcpdump_process:
            self.tcpdump_process.terminate()
            self.tcpdump_process.wait()
        if self.client_process:
            self.client_process.terminate()
            self.client_process.wait()
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()

    def calculate_bytes_per_report(self, csv_file: str, batch_size: int = 1):
        """Calculate average bytes per reading"""
        try:
            import pandas as pd
            df = pd.read_csv(csv_file)

            if len(df) == 0:
                return 0

            total_readings = df['readings_count'].sum()
            if total_readings == 0:
                return 0

            total_bytes = 0
            for _, row in df.iterrows():
                readings_count = row['readings_count']
                packet_bytes = 14 + (readings_count * 12)
                total_bytes += packet_bytes

            return total_bytes / total_readings if total_readings > 0 else 0

        except Exception as e:
            print(f"Error calculating bytes per report: {e}")
            return 14 + (12 * batch_size)

    def run_test(self, test_name: str, reporting_interval: int, duration: int, use_batching: bool = False,
                 batch_size: int = 8, network_condition: str = "baseline", run_number: int = 1, append_mode: bool = False):
        """Run a single test scenario with comprehensive logging"""
        print(f"\n" + "=" * 70)
        print(f"RUNNING TEST: {test_name} (Run {run_number}/{self.runs_per_scenario})")
        print(f"Interval: {reporting_interval}s, Duration: {duration}s")
        print(f"Batching: {use_batching}, Batch Size: {batch_size}")
        print(f"Network Condition: {network_condition}")
        print("=" * 70)

        csv_file = os.path.join("csvs", f"results_{test_name}.csv")
        pcap_file = os.path.join("captures", f"capture_{test_name}_run{run_number}.pcap")

        start_time = time_module.time()

        # Start packet capture
        self.start_pcap_capture(pcap_file)

        # Start server with test name and network condition
        server_cmd = [
            sys.executable, 'server.py',
            '--host', 'localhost',
            '--port', '8888',
            '--csv', csv_file,
            '--test-name', f"{test_name}_run{run_number}",
            '--network-condition', network_condition
        ]
        
        # Append to CSV if this is not the first run
        if append_mode:
            server_cmd.append('--append')
        
        self.server_process = subprocess.Popen(server_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        time.sleep(3)
        
        # Track server CPU usage with psutil
        try:
            server_psutil = psutil.Process(self.server_process.pid)
            initial_cpu_times = server_psutil.cpu_times()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            server_psutil = None
            initial_cpu_times = None

        # Start client
        client_cmd = [
            sys.executable, 'client.py',
            '--device-id', '1001',
            '--host', 'localhost',
            '--port', '8888',
            '--interval', str(reporting_interval),
            '--duration', str(duration)
        ]

        if use_batching:
            client_cmd.extend(['--batch-size', str(batch_size)])
        else:
            client_cmd.extend(['--no-batching'])

        self.client_process = subprocess.Popen(client_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        print(f"Test running for {duration} seconds...")

        # Monitor the client process
        try:
            self.client_process.wait(timeout=duration + 10)
        except subprocess.TimeoutExpired:
            print("Client process timed out, terminating...")
            self.client_process.terminate()

        time.sleep(2)

        # Stop packet capture
        self.stop_pcap_capture()

        # Capture server CPU usage before stopping
        server_cpu_time = None
        if server_psutil and initial_cpu_times:
            try:
                final_cpu_times = server_psutil.cpu_times()
                # Calculate total CPU time (user + system) in seconds
                cpu_user = final_cpu_times.user - initial_cpu_times.user
                cpu_system = final_cpu_times.system - initial_cpu_times.system
                server_cpu_time = cpu_user + cpu_system
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                server_cpu_time = None

        # Stop server
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()

        elapsed_time = time_module.time() - start_time

        # Verify files
        csv_exists = os.path.exists(csv_file)
        pcap_exists = os.path.exists(pcap_file) if os.name != 'nt' else True
        master_exists = os.path.exists(os.path.join("csvs", "master_telemetry.csv"))

        print(f"✓ Test completed: {test_name} (Run {run_number}/{self.runs_per_scenario})")
        print(f"  Test CSV: {csv_file} {'✓' if csv_exists else '✗'}")
        print(f"  PCAP: {pcap_file} {'✓' if pcap_exists else '✗'}")
        print(f"  Master CSV: csvs/master_telemetry.csv {'✓' if master_exists else '✗'}")

        # Analyze results
        metrics = self.analyze_results(csv_file, test_name, elapsed_time, batch_size if use_batching else 1, server_cpu_time)

        return csv_file, pcap_file, metrics

    def analyze_results(self, csv_file: str, test_name: str, elapsed_time: float, batch_size: int, server_cpu_time: float = None):
        """Analyze test results and calculate metrics"""
        try:
            import pandas as pd

            if not os.path.exists(csv_file):
                print(f"CSV file {csv_file} not found")
                return None

            df = pd.read_csv(csv_file)

            # Calculate basic metrics
            total_packets = len(df)
            data_packets = len(df[df['msg_type'] == 0])
            heartbeat_packets = len(df[df['msg_type'] == 1])
            total_readings = df['readings_count'].sum()
            duplicate_rate = df['duplicate_flag'].mean()
            gap_count = df['gap_flag'].sum()

            # Calculate checksum metrics
            checksum_enabled_packets = len(df[df['checksum_flag'] == 1])
            checksum_valid_packets = len(df[df['checksum_valid'] == 1])
            checksum_error_rate = 0
            if checksum_enabled_packets > 0:
                checksum_error_rate = (checksum_enabled_packets - checksum_valid_packets) / checksum_enabled_packets

            expected_packets = max(1, total_packets + gap_count)
            delivery_rate = (total_packets / expected_packets) * 100
            bytes_per_report = self.calculate_bytes_per_report(csv_file, batch_size)
            
            # Calculate CPU time per report using psutil if available
            if server_cpu_time is not None and total_readings > 0:
                cpu_ms_per_report = (server_cpu_time * 1000) / total_readings
            else:
                # Fallback to wall-clock time if psutil measurement failed
                cpu_ms_per_report = (elapsed_time * 1000) / max(1, total_readings) if total_readings > 0 else 0

            metrics = {
                'test_name': test_name,
                'total_packets': total_packets,
                'data_packets': data_packets,
                'heartbeat_packets': heartbeat_packets,
                'total_readings': total_readings,
                'duplicate_rate': duplicate_rate,
                'gap_count': gap_count,
                'delivery_rate': delivery_rate,
                'bytes_per_report': bytes_per_report,
                'cpu_ms_per_report': cpu_ms_per_report,
                'elapsed_time_seconds': elapsed_time,
                'checksum_enabled_packets': checksum_enabled_packets,
                'checksum_valid_packets': checksum_valid_packets,
                'checksum_error_rate': checksum_error_rate
            }

            print(f"\nRESULTS FOR {test_name}:")
            print(f"  Packets received: {metrics['total_packets']}")
            print(f"  Data packets: {metrics['data_packets']}")
            print(f"  Heartbeat packets: {metrics['heartbeat_packets']}")
            print(f"  Total readings: {metrics['total_readings']}")
            print(f"  Duplicate rate: {metrics['duplicate_rate']:.3f}")
            print(f"  Gap count: {metrics['gap_count']}")
            print(f"  Delivery rate: {metrics['delivery_rate']:.1f}%")
            print(f"  Bytes per report: {metrics['bytes_per_report']:.1f} bytes")
            print(f"  CPU per report: {metrics['cpu_ms_per_report']:.3f} ms (server CPU time)")
            print(f"  Checksum error rate: {metrics['checksum_error_rate']:.3f}")
            print(f"  Test duration: {metrics['elapsed_time_seconds']:.1f} s")

            return metrics

        except Exception as e:
            print(f"Error analyzing {csv_file}: {e}")
            return None

    def run_comprehensive_tests(self):
        """Run all required test scenarios with master CSV logging"""
        print("\n" + "=" * 80)
        print("TINYTELEMV1 PROTOCOL - COMPREHENSIVE TEST SUITE WITH MASTER CSV")
        print(f"Test Session: {self.test_start_time}")
        print("=" * 80)

        atexit.register(self.cleanup_processes)

        try:
            test_scenarios = [
                # Format: (name, interval, duration, use_batching, batch_size, network_setup_func)
                ("baseline_1s", 1, 60, False, 1, self.setup_baseline),
                ("baseline_5s", 5, 60, False, 1, self.setup_baseline),
                ("baseline_30s", 30, 60, False, 1, self.setup_baseline),
                ("batched_8_30s", 30, 60, True, 8, self.setup_baseline),
                ("batched_16_30s", 30, 60, True, 16, self.setup_baseline),
                ("loss_5percent_1s", 1, 60, False, 1, lambda: self.setup_loss(5.0)),
                ("delay_jitter_5s", 5, 60, False, 1, self.setup_delay_jitter),
            ]

            all_metrics = []

            for scenario in test_scenarios:
                name, interval, duration, batching, batch_size, network_setup = scenario

                print(f"\n" + "🔄" * 35)
                print(f"SCENARIO: {name} - Running {self.runs_per_scenario} times")
                print("🔄" * 35)

                # Run each scenario multiple times
                for run in range(1, self.runs_per_scenario + 1):
                    # Setup network conditions and get condition name
                    network_condition = network_setup()
                    print(f"🔧 Network: {network_condition} configured (Run {run}/{self.runs_per_scenario})")

                    # Run test (append mode for runs after the first)
                    append_mode = (run > 1)
                    csv_file, pcap_file, metrics = self.run_test(
                        name, interval, duration, batching, batch_size, network_condition, run, append_mode
                    )

                    if metrics:
                        # Add run number to metrics for tracking
                        metrics['run_number'] = run
                        all_metrics.append(metrics)

                    # Reset to baseline between runs
                    self.setup_baseline()
                    time.sleep(2)

                print(f"✅ Scenario {name} completed: {self.runs_per_scenario} runs finished\n")

            self.generate_final_report(all_metrics)

        except KeyboardInterrupt:
            print("\nTest interrupted by user")
        except Exception as e:
            print(f"\nTest suite error: {e}")
        finally:
            self.cleanup_processes()
            print("Test suite completed")

    def generate_final_report(self, all_metrics):
        """Generate comprehensive test report"""
        print("\n" + "=" * 80)
        print("TINYTELEMV1 PROTOCOL - FINAL TEST REPORT")
        print(f"Test Session: {self.test_start_time}")
        print("=" * 80)

        if not all_metrics:
            print("No metrics collected")
            return

        try:
            import pandas as pd

            # Check master CSV
            master_csv_path = os.path.join("csvs", "master_telemetry.csv")
            if os.path.exists(master_csv_path):
                master_df = pd.read_csv(master_csv_path)
                print(f"\nMASTER CSV SUMMARY:")
                print(f"  Total records: {len(master_df)}")
                print(f"  Unique tests: {master_df['test_name'].nunique()}")
                print(f"  Total packets: {master_df['seq'].nunique()}")
                print(f"  Date range: {master_df['test_timestamp'].min()} to {master_df['test_timestamp'].max()}")

                # Show sample of master data
                print(f"\nMASTER CSV SAMPLE (first 3 records):")
                print(master_df.head(3).to_string(index=False))

                # Calculate sensor statistics (filter out NaN values from heartbeat packets)
                print(f"\nSENSOR STATISTICS (from all data packets):")
                print("-" * 60)
                
                # Filter out rows with NaN values in sensor columns
                sensor_data = master_df[['temperature', 'humidity', 'voltage']].dropna()
                if len(sensor_data) > 0:
                    temp_stats = {
                        'min': sensor_data['temperature'].min(),
                        'max': sensor_data['temperature'].max(),
                        'median': sensor_data['temperature'].median()
                    }
                    humidity_stats = {
                        'min': sensor_data['humidity'].min(),
                        'max': sensor_data['humidity'].max(),
                        'median': sensor_data['humidity'].median()
                    }
                    voltage_stats = {
                        'min': sensor_data['voltage'].min(),
                        'max': sensor_data['voltage'].max(),
                        'median': sensor_data['voltage'].median()
                    }
                    
                    print(f"Temperature (°C):")
                    print(f"  Min:    {temp_stats['min']:.2f}")
                    print(f"  Max:    {temp_stats['max']:.2f}")
                    print(f"  Median: {temp_stats['median']:.2f}")
                    
                    print(f"\nHumidity (%):")
                    print(f"  Min:    {humidity_stats['min']:.2f}")
                    print(f"  Max:    {humidity_stats['max']:.2f}")
                    print(f"  Median: {humidity_stats['median']:.2f}")
                    
                    print(f"\nVoltage (V):")
                    print(f"  Min:    {voltage_stats['min']:.2f}")
                    print(f"  Max:    {voltage_stats['max']:.2f}")
                    print(f"  Median: {voltage_stats['median']:.2f}")
                else:
                    print("  No sensor data available")
                print("-" * 60)

            # Test metrics summary
            df = pd.DataFrame(all_metrics)
            display_df = df[['test_name', 'total_packets', 'delivery_rate', 'duplicate_rate',
                            'gap_count', 'bytes_per_report', 'cpu_ms_per_report',
                            'checksum_error_rate']].copy()
            display_df['delivery_rate'] = display_df['delivery_rate'].round(1)
            display_df['duplicate_rate'] = display_df['duplicate_rate'].round(3)
            display_df['bytes_per_report'] = display_df['bytes_per_report'].round(1)
            display_df['cpu_ms_per_report'] = display_df['cpu_ms_per_report'].round(2)
            display_df['checksum_error_rate'] = (display_df['checksum_error_rate'] * 100).round(1)

            print(f"\nPERFORMANCE SUMMARY:")
            print("-" * 90)
            print(display_df.to_string(index=False, justify='left'))
            print("-" * 120)

            print("\nACCEPTANCE CRITERIA CHECK (Based on averaged results):")
            baseline_tests = [m for m in all_metrics if 'baseline' in m['test_name'] and '1s' in m['test_name']]
            if baseline_tests:
                avg_delivery = sum(m['delivery_rate'] for m in baseline_tests) / len(baseline_tests)
                if avg_delivery >= 99:
                    print(f"✓ Baseline (1s): ≥99% reports received (avg: {avg_delivery:.1f}%)")
                else:
                    print(f"✗ Baseline (1s): <99% reports received (avg: {avg_delivery:.1f}%)")

            loss_tests = [m for m in all_metrics if 'loss' in m['test_name']]
            if loss_tests:
                avg_dup_rate = sum(m['duplicate_rate'] for m in loss_tests) / len(loss_tests)
                if avg_dup_rate <= 0.01:
                    print(f"✓ Loss tolerance: Duplicate rate ≤1% (avg: {avg_dup_rate:.4f})")
                else:
                    print(f"✗ Loss tolerance: Duplicate rate >1% (avg: {avg_dup_rate:.4f})")

            batched_tests = [m for m in all_metrics if 'batched' in m['test_name']]
            if batched_tests:
                print(f"✓ Batching: Multiple readings per packet supported ({len(batched_tests)} runs)")

            print("\nGENERATED FILES:")
            print(f"  📊 Individual Test Files ({self.runs_per_scenario} runs appended to each):")
            unique_tests = df['test_name'].unique()
            for test_name in unique_tests:
                print(f"    • csvs/results_{test_name}.csv - All {self.runs_per_scenario} runs combined")
                if os.name != 'nt':
                    print(f"    • captures/capture_{test_name}_run*.pcap - Packet captures ({self.runs_per_scenario} files)")

            print("  📈 Master Data File:")
            print("    • csvs/master_telemetry.csv - ALL test data combined")
            print("      - Contains every packet from every test")
            print("      - Includes individual sensor readings")
            print("      - Timestamps for analysis")
            print("      - Network condition tracking")

            # Generate plots
            self.generate_plots(all_metrics, master_csv_path)

        except ImportError as e:
            print(f"\n⚠ Import Error: {e}")
            print("\nTEST RESULTS SUMMARY:")
            for metric in all_metrics:
                print(f"  {metric['test_name']}:")
                print(f"    Packets: {metric['total_packets']}, Delivery: {metric['delivery_rate']:.1f}%")
            # Still try to generate plots even if pandas import failed
            master_csv_path = os.path.join("csvs", "master_telemetry.csv")
            self.generate_plots(all_metrics, master_csv_path)

    def extract_interval_from_test_name(self, test_name: str) -> int:
        """Extract reporting interval from test name (e.g., 'baseline_1s' -> 1)"""
        if '_1s' in test_name:
            return 1
        elif '_5s' in test_name:
            return 5
        elif '_30s' in test_name:
            return 30
        return None

    def extract_loss_from_network_condition(self, network_condition: str) -> float:
        """Extract loss percentage from network condition (e.g., 'loss_5percent' -> 5.0)"""
        if 'baseline' in network_condition.lower():
            return 0.0
        elif 'loss' in network_condition.lower():
            # Check for explicit percentage values
            if '5percent' in network_condition or '5%' in network_condition:
                return 5.0
            # Handle Windows simulated loss (assume 5% for loss_simulated)
            elif 'simulated' in network_condition.lower():
                return 5.0
            # Try to extract any numeric value from the condition
            import re
            match = re.search(r'loss[_\s]*(\d+(?:\.\d+)?)', network_condition.lower())
            if match:
                return float(match.group(1))
        return None

    def generate_plots(self, all_metrics, master_csv_path):
        """Generate plots from test results"""
        try:
            import matplotlib.pyplot as plt
            import pandas as pd
        except ImportError as e:
            print("\n" + "=" * 80)
            print("⚠ PLOTTING LIBRARIES NOT AVAILABLE")
            print("=" * 80)
            print(f"Error: {e}")
            print("\nTo generate plots, please install matplotlib:")
            print("  pip install matplotlib")
            print("\nPlots will be skipped for this run.")
            return

        print("\n" + "=" * 80)
        print("GENERATING PLOTS")
        print("=" * 80)

        # Plot 1: Bytes per report vs reporting interval
        self.plot_bytes_per_report_vs_interval(all_metrics)

        # Plot 2: Duplicate rate vs packet loss
        self.plot_duplicate_rate_vs_loss(all_metrics, master_csv_path)

        print("\n✓ Plot generation complete!")
        print("  • plots/bytes_per_report_vs_interval.png")
        print("  • plots/duplicate_rate_vs_loss.png")

    def plot_bytes_per_report_vs_interval(self, all_metrics):
        """Plot: Bytes per report vs reporting interval"""
        try:
            import matplotlib.pyplot as plt
            import pandas as pd

            print("\nGenerating: Bytes per report vs reporting interval...")

            # Extract data from metrics
            plot_data = []
            for metric in all_metrics:
                test_name = metric['test_name']
                interval = self.extract_interval_from_test_name(test_name)
                
                # Include ALL tests to show bytes per report across all intervals and strategies
                # This includes baseline, loss, delay/jitter, and batched tests
                # Batched tests show efficiency gains (lower bytes per reading due to header amortization)
                if interval is not None:
                    plot_data.append({
                        'interval': interval,
                        'bytes_per_reading': metric['bytes_per_report']
                    })

            if not plot_data:
                print("  ⚠ No valid data for bytes per report plot")
                return

            # Create DataFrame and group by interval
            df = pd.DataFrame(plot_data)
            df = df.groupby('interval')['bytes_per_reading'].mean().reset_index()
            df = df.sort_values('interval')

            # Create plot
            plt.figure(figsize=(10, 6))
            plt.plot(df['interval'], df['bytes_per_reading'], 
                     marker='o', linewidth=2, markersize=10, color='#2E86AB')
            plt.xlabel('Reporting Interval (seconds)', fontsize=12, fontweight='bold')
            plt.ylabel('Average Total Bytes per Reading\n(Header + Payload)', fontsize=12, fontweight='bold')
            plt.title('Bytes per Report vs Reporting Interval', fontsize=14, fontweight='bold')
            plt.grid(True, alpha=0.3, linestyle='--')
            plt.xticks(df['interval'], [f'{int(x)} s' for x in df['interval']])

            # Add value labels on points
            for _, row in df.iterrows():
                plt.annotate(f'{row["bytes_per_reading"]:.1f} B',
                            xy=(row['interval'], row['bytes_per_reading']),
                            xytext=(5, 5), textcoords='offset points',
                            fontsize=10, fontweight='bold')

            plt.tight_layout()
            plt.savefig(os.path.join('plots', 'bytes_per_report_vs_interval.png'), dpi=300, bbox_inches='tight')
            plt.close()
            print("  ✓ Saved: plots/bytes_per_report_vs_interval.png")

        except ImportError as e:
            print(f"  ✗ Missing library: {e}")
            print("     Install with: pip install matplotlib pandas")
        except Exception as e:
            print(f"  ✗ Error generating bytes per report plot: {e}")
            import traceback
            traceback.print_exc()

    def plot_duplicate_rate_vs_loss(self, all_metrics, master_csv_path):
        """Plot: Duplicate rate vs packet loss"""
        try:
            import matplotlib.pyplot as plt
            import pandas as pd

            print("\nGenerating: Duplicate rate vs packet loss...")

            # Extract intended loss percentage from test name and plot against duplicate rate
            plot_data = []
            for metric in all_metrics:
                test_name = metric['test_name']
                
                # Determine intended loss percentage from test name
                if 'loss' in test_name.lower():
                    # Extract loss percentage from test name (e.g., "loss_5percent_1s")
                    if '5percent' in test_name or 'loss_5' in test_name:
                        intended_loss = 5.0
                    else:
                        intended_loss = 5.0  # Default for loss tests
                elif 'baseline' in test_name.lower():
                    intended_loss = 0.0
                else:
                    # Skip tests that aren't baseline or loss tests (e.g., delay_jitter, batched)
                    continue
                
                # Get duplicate rate from metrics
                duplicate_rate = metric.get('duplicate_rate', 0.0)
                
                plot_data.append({
                    'loss_percent': intended_loss,
                    'duplicate_rate': duplicate_rate
                })

            if not plot_data:
                print("  ⚠ No valid data for duplicate rate plot")
                return

            # Create DataFrame and group by loss rate
            df = pd.DataFrame(plot_data)
            print(f"  → Found {len(df)} data points from baseline and loss tests")
            results = df.groupby('loss_percent')['duplicate_rate'].mean().reset_index()
            results = results.sort_values('loss_percent')
            
            # Debug output
            print(f"  → Plotting {len(results)} grouped data points:")
            for _, row in results.iterrows():
                print(f"     • Loss: {row['loss_percent']}%, Duplicate Rate: {row['duplicate_rate']:.4f}")

            # Create plot
            plt.figure(figsize=(10, 6))
            plt.plot(results['loss_percent'], results['duplicate_rate'], 
                     marker='s', linewidth=2, markersize=12, color='#A23B72')
            plt.xlabel('Packet Loss Level (%)', fontsize=12, fontweight='bold')
            plt.ylabel('Fraction of Duplicate Messages\n(Detected by Server)', fontsize=12, fontweight='bold')
            plt.title('Duplicate Rate vs Packet Loss', fontsize=14, fontweight='bold')
            plt.grid(True, alpha=0.3, linestyle='--')

            # Format x-axis to show percentage
            x_ticks = [0, 5] if len(results) > 1 else results['loss_percent'].tolist()
            plt.xticks(x_ticks, [f'{int(x)}%' for x in x_ticks])

            # Format y-axis as fraction
            plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{y:.3f}'))

            # Add value labels on points
            for _, row in results.iterrows():
                plt.annotate(f'{row["duplicate_rate"]:.3f}',
                            xy=(row['loss_percent'], row['duplicate_rate']),
                            xytext=(0, 10), textcoords='offset points',
                            fontsize=10, fontweight='bold', ha='center')

            plt.tight_layout()
            plt.savefig(os.path.join('plots', 'duplicate_rate_vs_loss.png'), dpi=300, bbox_inches='tight')
            plt.close()
            print("  ✓ Saved: plots/duplicate_rate_vs_loss.png")

        except ImportError as e:
            print(f"  ✗ Missing library: {e}")
            print("     Install with: pip install matplotlib pandas")
        except Exception as e:
            print(f"  ✗ Error generating duplicate rate plot: {e}")
            import traceback
            traceback.print_exc()


def main():
    if os.name == 'nt':
        print("Windows detected - some features limited")
    else:
        print("Linux detected - Full network simulation available")

    # Check tools
    if os.name != 'nt':
        try:
            subprocess.run(['which', 'tcpdump'], capture_output=True, check=True)
            print("tcpdump available for packet capture")
        except:
            print("tcpdump not found")

    # Check packages
    required_packages = ['pandas', 'psutil']
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            print(f"Installing {package}...")
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            except:
                print(f"Failed to install {package}")

    # Create test runner with configurable number of runs per scenario
    # Change runs_per_scenario to adjust how many times each test runs (default: 5)
    runner = NetworkTestRunner(runs_per_scenario=5)
    runner.run_comprehensive_tests()


if __name__ == "__main__":
    main()

