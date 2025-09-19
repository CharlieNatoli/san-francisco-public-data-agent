import docker
import uuid
import os
import json
import time
import struct
from typing import Dict, Any, Optional
from src.secrets import secrets_manager


INTERPRETER_SCRIPT = '''
import sys
import json
import traceback
import io
from contextlib import redirect_stdout, redirect_stderr

# Import pre-installed libraries
import numpy as np
import pandas as pd
import re
import datetime 


print("SANDBOX_READY", flush=True)

# Main execution loop
while True:
    try:
        # Read length of incoming code
        length_line = sys.stdin.readline().strip()
        if not length_line:
            continue
            
        code_length = int(length_line)
        print(f"DEBUG_INTERPRETER: Reading {code_length} bytes", file=sys.stderr, flush=True)
        
        # Read the exact amount of code
        code = sys.stdin.read(code_length)
        print(f"DEBUG_INTERPRETER: Received code: {code[:50]}...", file=sys.stderr, flush=True)
        
        # Capture outputs
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        
        result = None
        error = None
        
        try:
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                # Try to evaluate as expression first
                try:
                    compiled = compile(code, '<sandbox>', 'eval')
                    result = eval(compiled)
                except SyntaxError:
                    # Execute as statements if not an expression
                    compiled = compile(code, '<sandbox>', 'exec')
                    exec(compiled)
                    
                    # Try to get last line result if it looks like an expression
                    lines = [line.strip() for line in code.strip().split('\\n') if line.strip()]
                    if lines:
                        last_line = lines[-1]
                        if (not any(last_line.startswith(kw) for kw in 
                                  ['import', 'from', 'def', 'class', 'if', 'for', 'while', 'with', 'try', 'except']) 
                            and '=' not in last_line.split('#')[0]):
                            try:
                                result = eval(last_line)
                            except:
                                pass
                                
        except Exception as e:
            error = traceback.format_exc()
            
        # Prepare response
        response = {
            "output": stdout_capture.getvalue(),
            "error": error if error else stderr_capture.getvalue(),
            "result": repr(result) if result is not None else None
        }
        
        # Send response with markers
        response_json = json.dumps(response)
        print("RESULT_START", flush=True)
        print(response_json, flush=True) 
        print("RESULT_END", flush=True)
        
    except Exception as e:
        print("RESULT_START", flush=True)
        print(json.dumps({"output": "", "error": f"Interpreter error: {str(e)}", "result": None}), flush=True)
        print("RESULT_END", flush=True)
'''


class SecurePythonSandbox:
    def __init__(self, data_folder: str = None):
        self.client = docker.from_env()
        self.container_name = f"sandbox-{uuid.uuid4().hex[:8]}"
        # Default to data folder using helper function
        if data_folder is None:
            data_folder = self._get_app_data_folder()
        print(f"🤖 Data folder: {data_folder}")
        self.data_folder = os.path.abspath(data_folder)
        self.container = None
        self.socket = None
        self.image_name = "python-sandbox:latest"
        
    def _get_app_data_folder(self) -> str:
        """Get the appropriate data folder path, handling Docker vs local execution."""
        # Check if we're running inside a Docker container
        if os.path.exists('/.dockerenv') or os.path.exists('/app/src'):
            # We're in the main Docker container, need to use host path for volume mounting
            # Check if HOST_DATA_PATH environment variable is set
            host_data_path = secrets_manager.get_secret("HOST_DATA_PATH")
            print(f"🤖 Host data path: {host_data_path}")
            if host_data_path:
                return host_data_path
            else:
                # Fallback: assume standard docker-compose setup where host path matches container structure
                # This will need to be the actual host path where the project exists
                raise RuntimeError(
                    "Running in Docker but HOST_DATA_PATH environment variable not set. "
                    "Please set HOST_DATA_PATH to the absolute path of the data folder on the host machine."
                )
        else:
            # Running locally, use relative path calculation
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            return os.path.join(project_root, "data")
        
    def _build_image_if_needed(self):
        """Build the sandbox image if it doesn't exist."""
        try:
            self.client.images.get(self.image_name)
            print(f"DEBUG: Image {self.image_name} already exists")
        except docker.errors.ImageNotFound:
            print(f"DEBUG: Building image {self.image_name}...")
            # Build from Dockerfile.sandbox
            self.client.images.build(
                path=os.path.dirname(os.path.dirname(os.path.dirname(__file__))),  # Go to project root
                dockerfile="Dockerfile.sandbox",
                tag=self.image_name
            )
            print(f"DEBUG: Image {self.image_name} built successfully")
        
    def _read_docker_frame(self, timeout=5):
        """Read a single frame from Docker's multiplexed stream."""
        if not self.socket:
            return None
            
        # try:
        self.socket.settimeout(timeout)
        
        # Read 8-byte header: [stream_type(1), padding(3), size(4)]
        header = b''
        while len(header) < 8:
            chunk = self.socket.recv(8 - len(header))
            if not chunk:
                # print("DEBUG: Socket closed while reading header")
                return None
            header += chunk
            
        # Parse header
        stream_type = header[0]
        size = struct.unpack('>I', header[4:8])[0]
        
        # print(f"DEBUG: Frame header - stream_type={stream_type}, size={size}")
        
        # Read the payload
        data = b''
        while len(data) < size:
            chunk = self.socket.recv(min(size - len(data), 4096))
            if not chunk:
                # print("DEBUG: Socket closed while reading payload")
                return None
            data += chunk
            
        # print(f"DEBUG: Read {len(data)} bytes: {data[:100]}...")
        return {
            'stream_type': stream_type,  # 1=stdout, 2=stderr
            'data': data.decode('utf-8', errors='ignore')
        }
        
        # except Exception as e:
        #     print(f"DEBUG: Error reading frame: {e}")
        #     return None
    
    def _write_to_container(self, data: str):
        """Write data to container stdin."""
        if not self.socket:
            # print("DEBUG: No socket available for writing")
            return False
            
        try:
            data_bytes = data.encode('utf-8')
            # print(f"DEBUG: Writing {len(data_bytes)} bytes to container")
            bytes_sent = self.socket.send(data_bytes)
            # print(f"DEBUG: Sent {bytes_sent} bytes")
            return True
        except Exception as e:
            # print(f"DEBUG: Error writing to container: {e}")
            return False
    
    def start_container(self):
        """Start the sandbox container with persistent Python session."""
        if self.container:
            # print("DEBUG: Container already running")
            return
            
        # print(f"DEBUG: Starting container {self.container_name}")
        
        # Build image if needed
        self._build_image_if_needed()
        
        
        # Start container
        self.container = self.client.containers.run(
            self.image_name,  
            command = ["python3", "-u", "-c", INTERPRETER_SCRIPT],
            stdin_open=True,
            tty=False,
            detach=True,
            name=self.container_name,
            volumes={self.data_folder: {'bind': '/data', 'mode': 'ro'}},
            working_dir="/workspace",
            network_mode="none",  # No network access after container starts
            mem_limit="512m",
            cpu_quota=50000,
            pids_limit=50,
            remove=False
        )
        
        # print(f"DEBUG: Container started: {self.container.id[:12]}")
                # After sending the interpreter script
        time.sleep(2)  # Give it time to process
        logs = self.container.logs(stdout=True, stderr=True)
        # print(f"Container logs: {logs.decode('utf-8')}")
        
        # Wait for container to be running
        for i in range(10):
            self.container.reload()
            if self.container.status == 'running':
                # print(f"DEBUG: Container running after {i * 0.5}s")
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("Container failed to start")
            
        # Attach socket for communication
        # print("DEBUG: Attaching socket...")
        self.socket = self.container.attach_socket(
            params={'stdin': 1, 'stdout': 1, 'stderr': 1, 'stream': 1}
        )._sock
        
        # Send interpreter script
        # print("DEBUG: Sending interpreter script...") 
    
    def run_code(self, code: str) -> Dict[str, Any]:
        """Execute code in the persistent container session."""
        if not self.container:
            self.start_container()
            
        # print(f"DEBUG: Executing code ({len(code)} chars)")
        # Send code length + code to container
        message = f"{len(code)}\n{code}"
        if not self._write_to_container(message):
            return {"output": "", "error": "Failed to send code to container"}
        
        # Read response frames until we get complete result
        response_data = ""
        timeout_time = time.time() + 10  # 10 second timeout
        
        while time.time() < timeout_time:
            frame = self._read_docker_frame(timeout=2)
            if not frame:
                continue
                
            response_data += frame['data']
            
            # Check for complete response
            if "RESULT_START" in response_data and "RESULT_END" in response_data:
                break
        
        # Parse response
        try:
            start_idx = response_data.index("RESULT_START") + len("RESULT_START")
            end_idx = response_data.index("RESULT_END")
            json_str = response_data[start_idx:end_idx].strip()
            
            # print(f"DEBUG: Raw JSON response: {json_str[:200]}...")
            
            result_data = json.loads(json_str)
            
            # Combine output and result like Jupyter
            output_parts = []
            if result_data.get("output"):
                output_parts.append(result_data["output"])
            if result_data.get("result"):
                output_parts.append(result_data["result"])
                
            return {
                "output": "".join(output_parts),
                "error": result_data.get("error", "")
            }
            
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            # print(f"DEBUG: Failed to parse response: {e}")
            # print(f"DEBUG: Raw response data: {response_data[:500]}")
            return {
                "output": "",
                "error": f"Failed to parse container response: {str(e)}"
            }
    
    def stop_container(self):
        """Stop and cleanup container."""
        # print("DEBUG: Stopping container")
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
            
        if self.container:
            try:
                self.container.stop(timeout=5)
                self.container.remove()
                # print(f"DEBUG: Container {self.container_name} stopped and removed")
            except Exception as e:
                print(f"DEBUG: Error stopping container: {e}")
            self.container = None
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop_container()