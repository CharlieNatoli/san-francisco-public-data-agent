import docker
import uuid
import os
import json
import time
from typing import Dict, Any, Optional

class SecurePythonSandbox:
    def __init__(self, data_folder: str = "./data"):
        self.client = docker.from_env()
        self.container_name = f"sandbox-{uuid.uuid4().hex[:8]}"
        self.data_folder = os.path.abspath(data_folder)
        self.container = None
        
    def start_container(self):
        """Start the sandbox container with a persistent Python session."""
        if self.container:
            return
            
        # Create a custom Python script that will run as our persistent interpreter
        init_script = '''
#import sys
#import json
#import traceback
#import io
#from contextlib import redirect_stdout, redirect_stderr

## Pre-import common libraries
#import numpy as np
#import pandas as pd
#import re
#import datetime

print("SANDBOX_READY", flush=True)

# Main execution loop
while True:
    try:
        # Read the code length first
        length_str = sys.stdin.readline().strip()
        if not length_str:
            continue
            
        code_length = int(length_str)
        
        # Read the exact amount of code
        code = sys.stdin.read(code_length)
        
        # Capture stdout and stderr
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        
        result = None
        error = None
        
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            try:
                # Try to evaluate as an expression first (to get the last value)
                compiled = compile(code, '<input>', 'eval')
                result = eval(compiled)
            except:
                # If that fails, execute as statements
                try:
                    compiled = compile(code, '<input>', 'exec')
                    exec(compiled)
                    # Try to get the last line's value if it's an expression
                    lines = code.strip().split('\\n')
                    if lines:
                        last_line = lines[-1].strip()
                        if last_line and not any(last_line.startswith(kw) for kw in 
                            ['import ', 'from ', 'def ', 'class ', 'if ', 'for ', 'while ', 'with ', 'try:', 'except', '=']):
                            try:
                                result = eval(last_line)
                            except:
                                pass
                except Exception as e:
                    error = traceback.format_exc()
        
        # Prepare output
        output_data = {
            "output": stdout_capture.getvalue(),
            "error": error if error else stderr_capture.getvalue(),
            "result": repr(result) if result is not None else None
        }
        
        # Send response
        print("RESULT_START", flush=True)
        print(json.dumps(output_data), flush=True)
        print("RESULT_END", flush=True)
        
    except Exception as e:
        print("RESULT_START", flush=True)
        print(json.dumps({"output": "", "error": str(e), "result": None}), flush=True)
        print("RESULT_END", flush=True)
'''
        
        # Start the container
        self.container = self.client.containers.run(
            "python:3.11-slim",
            command="sh -c 'pip install --no-cache-dir numpy pandas > /dev/null 2>&1 && exec python3 -u'",
            stdin_open=True,
            tty=False,
            detach=True,
            name=self.container_name,
            volumes={self.data_folder: {'bind': '/data', 'mode': 'ro'}},
            working_dir="/workspace",
            network_mode="none",      # No network access after pip install
            mem_limit="512m",         # Memory limit
            cpu_quota=50000,          # 50% of one CPU core
            pids_limit=50,            # Process limit
            remove=False
        )
        
        # Wait a moment for container to be ready
        time.sleep(2)
        
        # Send the initialization script
        socket = self.container.attach_socket(params={'stdin': 1, 'stdout': 1, 'stream': 1})
        socket._sock.send(init_script.encode('utf-8'))
        
        # Wait for ready signal
        ready = False
        timeout = time.time() + 30
        buffer = b""
        
        while time.time() < timeout:
            try:
                data = socket._sock.recv(1024)
                buffer += data
                time.sleep
                if b"SANDBOX_READY" in buffer:
                    ready = True
                    break
            except:
                time.sleep(0.1)
                
        if not ready:
            raise RuntimeError("Container failed to initialize")
            
        socket.close()
        
    def run_code(self, code: str) -> Dict[str, Any]:
        """
        Execute code in the container, maintaining state across calls.
        
        Returns:
            Dict with:
            - 'output': The printed output from the code (stdout)
            - 'error': Any error messages if the code failed
            - 'result': The value of the last expression (like Jupyter cells)
        """
        if not self.container:
            self.start_container()
            
        # Attach to container
        socket = self.container.attach_socket(params={'stdin': 1, 'stdout': 1, 'stream': 1})
        
        try:
            # Send code length first, then the code
            code_bytes = code.encode('utf-8')
            length_msg = f"{len(code_bytes)}\n".encode('utf-8')
            socket._sock.send(length_msg)
            socket._sock.send(code_bytes)
            
            # Read response
            buffer = b""
            timeout = time.time() + 10
            result_started = False
            
            while time.time() < timeout:
                try:
                    data = socket._sock.recv(4096)
                    if not data:
                        break
                    buffer += data
                    print(buffer)
                    
                    
                    # Check if we have a complete response
                    if b"RESULT_START" in buffer and b"RESULT_END" in buffer:
                        break
                except:
                    time.sleep(2)
            
            # Parse the response
            response_str = buffer.decode('utf-8', errors='ignore')
            
            if "RESULT_START" in response_str and "RESULT_END" in response_str:
                start_idx = response_str.index("RESULT_START") + len("RESULT_START")
                end_idx = response_str.index("RESULT_END")
                json_str = response_str[start_idx:end_idx].strip()
                
                try:
                    result_data = json.loads(json_str)
                    
                    # Format the final output
                    output_parts = []
                    
                    # Add any printed output
                    if result_data.get("output"):
                        output_parts.append(result_data["output"])
                    
                    # Add the result value (what would appear as cell output in Jupyter)
                    if result_data.get("result"):
                        if output_parts:
                            output_parts.append(result_data["result"])
                        else:
                            output_parts = [result_data["result"]]
                    
                    return {
                        "output": "".join(output_parts) if output_parts else "",
                        "error": result_data.get("error", "")
                    }
                except json.JSONDecodeError:
                    return {
                        "output": "",
                        "error": f"Failed to parse response: {json_str}"
                    }
            else:
                return {
                    "output": "",
                    "error": "Timeout or incomplete response from container"
                }
                
        finally:
            socket.close()
            
    def stop_container(self):
        """Stop and remove the container."""
        if self.container:
            try:
                self.container.stop(timeout=5)
                self.container.remove()
            except:
                pass
            self.container = None
            
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_container()