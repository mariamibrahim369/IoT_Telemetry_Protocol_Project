#!/usr/bin/env python3
"""
Simple Test Orchestrator for TinyTelemV1 Protocol
Starts one server and multiple clients with different configurations
"""

import subprocess
import time
import sys
import argparse
import os
import json


class SimpleTestOrchestrator:
    """Simple orchestrator - just starts server and clients"""
    
    def __init__(self, session_name="test_session"):
        self.session_name = session_name
        self.server_process = None
        self.client_processes = []
    
    def start_server(self, host='localhost', port=8888):
        """Start the server"""
        print(f"\n{'='*70}")
        print("STARTING SERVER")
        print(f"{'='*70}")
        
        server_cmd = [
            sys.executable, 'server.py',
            '--host', host,
            '--port', str(port),
            '--session', self.session_name
        ]
        
        self.server_process = subprocess.Popen(server_cmd)
        time.sleep(3)  # Give server time to start
        
        print(f"✓ Server started (PID: {self.server_process.pid})")
        print(f"  Session: {self.session_name}")
        print(f"  Listening on {host}:{port}")
        return self.server_process
    
    def start_client(self, device_id, interval=1, duration=60, 
                     batch_size=None, loss_rate=0.0, jitter_ms=0, 
                     host='localhost', port=8888):
        """Start a client with network simulation"""
        client_cmd = [
            sys.executable, 'client.py',
            '--device-id', str(device_id),
            '--host', host,
            '--port', str(port),
            '--interval', str(interval),
            '--duration', str(duration)
        ]
        
        if batch_size:
            client_cmd.extend(['--batch-size', str(batch_size)])
        else:
            client_cmd.append('--no-batching')
        
        # Add network simulation parameters
        if loss_rate > 0:
            client_cmd.extend(['--loss-rate', str(loss_rate)])
        if jitter_ms > 0:
            client_cmd.extend(['--jitter-ms', str(jitter_ms)])
        
        client_proc = subprocess.Popen(client_cmd, 
                                      stdout=subprocess.DEVNULL, 
                                      stderr=subprocess.DEVNULL)
        self.client_processes.append(client_proc)
        
        # Build info string
        info_parts = [f"interval={interval}s"]
        if batch_size:
            info_parts.append(f"batch={batch_size}")
        if loss_rate > 0:
            info_parts.append(f"loss={loss_rate}%")
        if jitter_ms > 0:
            info_parts.append(f"jitter={jitter_ms}ms")
        info_str = ", ".join(info_parts)
        
        print(f"  ✓ Client {device_id} started ({info_str})")
        return client_proc
    
    def wait_for_clients(self):
        """Wait for all clients to complete"""
        print(f"\nWaiting for {len(self.client_processes)} clients to complete...")
        
        for i, client in enumerate(self.client_processes, 1):
            client.wait()
            print(f"  ✓ Client {i}/{len(self.client_processes)} completed")
        
        print("\n✓ All clients completed")
        print("Stopping server (Ctrl+C)...")
        print("Server will analyze data and generate plots on shutdown")
    
    def stop_server(self):
        """Stop the server (triggers analysis)"""
        if self.server_process:
            print("\nSending shutdown signal to server...")
            self.server_process.terminate()
            self.server_process.wait()
            print("✓ Server stopped and analysis complete")
    
    def write_client_metadata(self, scenarios):
        """Write client configuration metadata for server to use"""
        import json
        
        # Ensure output directory exists
        os.makedirs('output', exist_ok=True)
        
        metadata = {}
        for device_id, interval, batch_size, loss_rate, jitter_ms, description in scenarios:
            metadata[str(device_id)] = {
                'interval': interval,
                'batch_size': batch_size if batch_size else 1,
                'loss_rate': loss_rate,
                'jitter_ms': jitter_ms,
                'description': description
            }
        
        config_file = os.path.join('output', f'{self.session_name}_config.json')
        with open(config_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"✓ Wrote client configuration to {config_file}")
    
    def cleanup(self):
        """Cleanup any remaining processes"""
        for client in self.client_processes:
            if client.poll() is None:
                client.terminate()
        
        if self.server_process and self.server_process.poll() is None:
            self.server_process.terminate()
    
    def run_default_test_suite(self, duration=60):
        """Run default test suite with 7 different client configurations"""
        print(f"\n{'='*70}")
        print("RUNNING DEFAULT TEST SUITE")
        print(f"{'='*70}")
        print(f"Duration: {duration} seconds per test")
        print(f"Session: {self.session_name}")
        print(f"{'='*70}\n")
        
        # Define test scenarios
        scenarios = [
            # (device_id, interval, batch_size, loss_rate, jitter_ms, description)
            (1001, 1, None, 0.0, 0, "Baseline 1s interval"),
            (1002, 5, None, 0.0, 0, "Baseline 5s interval"),
            (1003, 30, None, 0.0, 0, "Baseline 30s interval"),
            (1004, 30, 8, 0.0, 0, "Batched (8 readings) 30s interval"),
            (1005, 30, 16, 0.0, 0, "Batched (16 readings) 30s interval"),
            (1006, 1, None, 5.0, 0, "5% packet loss simulation"),
            (1007, 5, None, 0.0, 10, "10ms jitter simulation"),
        ]
        
        # Write client metadata config for server
        self.write_client_metadata(scenarios)
        
        # Start server
        self.start_server()
        
        print(f"\n{'='*70}")
        print("STARTING CLIENTS")
        print(f"{'='*70}")
        
        # Start all clients
        for device_id, interval, batch_size, loss_rate, jitter_ms, description in scenarios:
            self.start_client(device_id, interval, duration, batch_size, loss_rate, jitter_ms)
            print(f"    {description}")
        
        print(f"{'='*70}")
        
        # Wait for clients to finish
        self.wait_for_clients()
        
        # Give server a moment to process final packets
        time.sleep(2)
        
        # Stop server (triggers analysis)
        self.stop_server()
        
        print(f"\n{'='*70}")
        print("TEST SUITE COMPLETE")
        print(f"{'='*70}")
        print(f"Output files:")
        print(f"  - output/{self.session_name}.csv")
        print(f"  - output/{self.session_name}.pcap")
        print(f"  - output/plots/packets_per_device.png")
        print(f"  - output/plots/temperature_over_time.png")
        print(f"  - output/plots/quality_metrics.png")
        print(f"{'='*70}")


def main():
    parser = argparse.ArgumentParser(
        description='Simple Test Orchestrator for TinyTelemV1 Protocol',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run default test suite (7 clients, 60 seconds)
  python test_runner.py
  
  # Custom session name
  python test_runner.py --session my_experiment
  
  # Shorter duration
  python test_runner.py --duration 30
  
  # Manual mode (you start clients yourself)
  python test_runner.py --manual
        """
    )
    
    parser.add_argument('--session', default='test_session',
                       help='Session name for output files')
    parser.add_argument('--duration', type=int, default=60,
                       help='Duration for each client (seconds)')
    parser.add_argument('--manual', action='store_true',
                       help='Just start server, you start clients manually')
    
    args = parser.parse_args()
    
    orchestrator = SimpleTestOrchestrator(args.session)
    
    try:
        if args.manual:
            # Manual mode - just start server
            print("\nMANUAL MODE: Starting server only")
            print("Start your own clients with:")
            print("  python client.py --device-id 1001 --interval 1 --duration 60")
            print("\nPress Ctrl+C to stop server and analyze data\n")
            
            orchestrator.start_server()
            orchestrator.server_process.wait()
        else:
            # Automated test suite
            orchestrator.run_default_test_suite(args.duration)
    
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        orchestrator.cleanup()
    except Exception as e:
        print(f"\nError: {e}")
        orchestrator.cleanup()
        sys.exit(1)


if __name__ == "__main__":
    main()
