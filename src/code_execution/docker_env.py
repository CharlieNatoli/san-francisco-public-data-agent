"""
Docker-based Python sandbox for secure code execution.
"""
from typing import Any, Dict, Optional
import docker
import os
import re
import time
import socket


import docker
import uuid
from typing import Dict, Any


import docker
import uuid
import os
import json
import threading
import queue
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

class JupyterPythonSandbox:
    """
    A secure Python sandbox for running data analysis code with persistent state.
    Includes common data science libraries while maintaining strict security boundaries.
    """
    
    # Define the data analysis packages we want to include
    DATA_ANALYSIS_PACKAGES = [
        "numpy",
        "pandas",
        "scikit-learn",
        "scipy",
        "statsmodels",
    ]
    
    def __init__(self, 
                 data_folder: str = "./data",
                 output_folder: str = "./output",
                 memory_limit: str = "2g",
                 cpu_quota: int = 100000):  # 100% of one CPU core
        """
        Initialize the sandbox with configurable resource limits.
        
        Args:
            data_folder: Folder containing input data (read-only access)
            output_folder: Folder for saving analysis outputs (write access)
            memory_limit: Docker memory limit (e.g., "512m", "2g")
            cpu_quota: CPU quota (100000 = 100% of one CPU core)
        """
        self.client = docker.from_env()
        self.container_name = f"data-sandbox-{uuid.uuid4().hex[:8]}"
        self.data_folder = os.path.abspath(data_folder)
        self.output_folder = os.path.abspath(output_folder)
        self.memory_limit = memory_limit
        self.cpu_quota = cpu_quota
        self.container = None
        self.exec_id = None
        self.socket = None
        
        # Create output folder if it doesn't exist
        os.makedirs(self.output_folder, exist_ok=True)
        
        # Build custom image with data analysis packages
        self.image_name = "secure-data-analysis:latest"
        self._ensure_image_exists()
    
    def _ensure_image_exists(self):
        """Build or verify the custom Docker image with data analysis packages."""
        try:
            self.client.images.get(self.image_name)
            print(f"Using existing image: {self.image_name}")
        except docker.errors.ImageNotFound:
            print("Building custom image with data analysis packages...")
            self._build_custom_image()
    
    def _build_custom_image(self):
        """Build a custom Docker image with all required data analysis packages."""
        
        # Create a Dockerfile with all necessary packages
        dockerfile_content = '''
FROM python:3.11-slim

# Install system dependencies for data science packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    gfortran \
    libopenblas-dev \
    liblapack-dev \
    libhdf5-dev \
    libfreetype6-dev \
    libpng-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user for running code
RUN useradd -m -s /bin/bash -u 1000 sandbox_user

# Set working directory
WORKDIR /workspace

# Install Python packages as root (for system-wide availability)
RUN pip install --no-cache-dir \
    numpy==1.24.3 \
    pandas==2.0.3 \
    matplotlib==3.7.2 \
    seaborn==0.12.2 \
    scikit-learn==1.3.0 \
    scipy==1.11.1 \
    statsmodels==0.14.0 \
    plotly==5.15.0 \
    openpyxl==3.1.2 \
    xlrd==2.0.1 \
    tables==3.8.0 \
    ipython==8.14.0 \
    jupyter==1.0.0

# Configure matplotlib to use non-interactive backend
RUN echo "import matplotlib; matplotlib.use('Agg')" > /etc/pythonrc
ENV PYTHONSTARTUP=/etc/pythonrc

# Set up secure environment
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Switch to non-root user
USER sandbox_user

# Set up IPython configuration for better interactive experience
RUN ipython profile create && \
    echo "c.InteractiveShell.ast_node_interactivity = 'all'" >> ~/.ipython/profile_default/ipython_config.py
'''
        
        # Create a temporary directory for the Dockerfile
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            dockerfile_path = os.path.join(tmpdir, 'Dockerfile')
            with open(dockerfile_path, 'w') as f:
                f.write(dockerfile_content)
            
            # Build the image
            print("Building Docker image (this may take a few minutes)...")
            _, build_logs = self.client.images.build(
                path=tmpdir,
                tag=self.image_name,
                rm=True,
                forcerm=True
            )
            
            # Print build progress
            for log in build_logs:
                if 'stream' in log:
                    print(log['stream'].strip())
        
        print(f"Successfully built image: {self.image_name}")
    
    def start_container(self):
        """Start the secure container with data analysis capabilities."""
        
        # Check if container already exists
        try:
            existing = self.client.containers.get(self.container_name)
            existing.stop()
            existing.remove()
            print(f"Removed existing container: {self.container_name}")
        except docker.errors.NotFound:
            pass
        
        print(f"Starting secure container: {self.container_name}")
        
        # Configure volume mounts
        volumes = {
            self.data_folder: {
                'bind': '/data',
                'mode': 'ro'  # Read-only access to input data
            },
            self.output_folder: {
                'bind': '/output',
                'mode': 'rw'  # Read-write access for outputs
            }
        }
        
        # Start the container with security restrictions
        self.container = self.client.containers.run(
            self.image_name,
            command="python3 -u -i",  # Unbuffered, interactive Python
            name=self.container_name,
            detach=True,
            stdin_open=True,
            tty=False,
            
            # Volume mounts
            volumes=volumes,
            working_dir="/workspace",
            
            # Security restrictions
            network_mode="none",              # No network access
            mem_limit=self.memory_limit,      # Memory limit
            memswap_limit=self.memory_limit,  # No swap beyond memory limit
            cpu_quota=self.cpu_quota,         # CPU limit
            cpu_period=100000,                # CPU period (with quota)
            pids_limit=100,                   # Process limit
            
            # Additional security options
            security_opt=[
                "no-new-privileges",  # Prevent privilege escalation
            ],
            cap_drop=["ALL"],  # Drop all Linux capabilities
            
            # Read-only root filesystem with specific writable directories
            read_only=True,
            tmpfs={
                "/tmp": "size=100M,noexec,nosuid,nodev",
                "/workspace": "size=500M,nosuid,nodev",
                "/home/sandbox_user/.cache": "size=100M,nosuid,nodev",
                "/home/sandbox_user/.local": "size=100M,nosuid,nodev",
            },
            
            # Cleanup
            auto_remove=False,
            remove=False
        )
        
        # Wait for container to be ready
        time.sleep(1)
        
        # Initialize the Python environment
        self._initialize_python_environment()
        
        print("Container started successfully")
    
    def _initialize_python_environment(self):
        """Initialize the Python environment with imports and settings."""
        
        initialization_code = """
# Standard imports
import os
import sys
import json
import warnings
warnings.filterwarnings('ignore')

# Data analysis imports
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import sklearn
from datetime import datetime, timedelta

# Configure pandas display options
pd.set_option('display.max_rows', 100)
pd.set_option('display.max_columns', 50)
pd.set_option('display.width', 120)
pd.set_option('display.float_format', '{:.4f}'.format)

# Configure matplotlib for non-interactive backend
import matplotlib
matplotlib.use('Agg')
plt.style.use('seaborn-v0_8-darkgrid')

# Set up paths
DATA_PATH = '/data'
OUTPUT_PATH = '/output'

# Helper function to save figures
def save_figure(name, dpi=100):
    '''Save the current matplotlib figure to the output directory'''
    filepath = os.path.join(OUTPUT_PATH, f"{name}.png")
    plt.savefig(filepath, dpi=dpi, bbox_inches='tight')
    print(f"Figure saved to: {filepath}")
    return filepath

# Helper function to save dataframes
def save_dataframe(df, name, index=False):
    '''Save a pandas DataFrame to CSV in the output directory'''
    filepath = os.path.join(OUTPUT_PATH, f"{name}.csv")
    df.to_csv(filepath, index=index)
    print(f"DataFrame saved to: {filepath}")
    return filepath

print("Environment initialized successfully!")
print(f"Available packages: numpy {np.__version__}, pandas {pd.__version__}, sklearn {sklearn.__version__}")
print(f"Data directory: {DATA_PATH}")
print(f"Output directory: {OUTPUT_PATH}")
print("Helper functions available: save_figure(name), save_dataframe(df, name)")
"""
        
        # Execute initialization code
        result = self.run_code(initialization_code)
        if result['exit_code'] != 0:
            print(f"Warning: Initialization had issues: {result.get('stderr', '')}")
    
    def run_code(self, code: str, timeout: int = 30) -> Dict[str, Any]:
        """
        Execute a Python command in the container and return results.
        
        This method handles the low-level execution and output capture.
        """
        if not self.container:
            self.start_container()
        
        # Create a unique marker to identify command completion
        marker = f"__EXEC_COMPLETE_{uuid.uuid4().hex[:8]}__"
        
        # Wrap the code to capture outputs properly
        wrapped_code = f'''
import sys
import io
import traceback

__original_stdout = sys.stdout
__original_stderr = sys.stderr
__stdout_capture = io.StringIO()
__stderr_capture = io.StringIO()

try:
    # Redirect stdout/stderr
    sys.stdout = __stdout_capture
    sys.stderr = __stderr_capture
    
    # Execute the user code
    exec("""{code.replace('"""', '\\"""')}""")
    
    # Restore original stdout/stderr
    sys.stdout = __original_stdout
    sys.stderr = __original_stderr
    
    # Print captured output
    __output = __stdout_capture.getvalue()
    __errors = __stderr_capture.getvalue()
    
    if __output:
        print(__output, end='')
    if __errors:
        print(__errors, end='', file=sys.stderr)
    
except Exception as e:
    sys.stdout = __original_stdout
    sys.stderr = __original_stderr
    print(traceback.format_exc(), file=sys.stderr)

print("{marker}")
'''
        
        # Execute the wrapped code
        exec_result = self.container.exec_run(
            cmd=["python3", "-c", wrapped_code],
            stdout=True,
            stderr=True,
            demux=True  # Separate stdout and stderr
        )
        
        stdout = exec_result.output[0].decode('utf-8') if exec_result.output[0] else ""
        stderr = exec_result.output[1].decode('utf-8') if exec_result.output[1] else ""
        
        # Remove the marker from output
        if marker in stdout:
            stdout = stdout.replace(marker, "").strip()
        
        return {
            'stdout': stdout,
            'stderr': stderr,
            'exit_code': exec_result.exit_code,
            'success': exec_result.exit_code == 0
        }
    
    def run_code(self, code: str, timeout: int = 30) -> Dict[str, Any]:
        """
        Execute data analysis code in the sandbox.
        
        Args:
            code: Python code to execute
            timeout: Maximum execution time in seconds
            
        Returns:
            Dictionary containing execution results with keys:
            - stdout: Standard output
            - stderr: Standard error output  
            - exit_code: Process exit code
            - success: Boolean indicating if execution succeeded
            - files_created: List of files created in output directory
        """
        if not self.container:
            self.start_container()
        
        # Get list of files before execution
        files_before = set(os.listdir(self.output_folder))
        
        # Execute the code
        result = self._execute_command(code, timeout)
        
        # Check for new files created
        files_after = set(os.listdir(self.output_folder))
        new_files = list(files_after - files_before)
        
        if new_files:
            result['files_created'] = new_files
            result['stdout'] += f"\n\nFiles created: {', '.join(new_files)}"
        
        return result
    
    def list_data_files(self) -> List[str]:
        """List all files available in the data directory."""
        try:
            files = os.listdir(self.data_folder)
            return sorted(files)
        except Exception as e:
            return []
    
    def stop_container(self):
        """Stop and remove the container."""
        if self.container:
            try:
                print(f"Stopping container: {self.container_name}")
                self.container.stop(timeout=5)
                self.container.remove()
                print("Container removed successfully")
            except Exception as e:
                print(f"Error during cleanup: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        self.start_container()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
 


# class JupyterPythonSandbox(object):
#     def __init__(self, data_folder: str = "./data", container_name: str = "python-sandbox"):
#         self.client = docker.from_env()
#         self.container_name = container_name
#         self.data_folder = os.path.abspath(data_folder)
#         self.container = None
#         self.ipython_exec = None  # Docker exec instance for IPython
#         self.socket = None  # Socket for communication with IPython
#         print(f"JupyterPythonSandbox initialized with data folder: {self.data_folder} and container name: {self.container_name}")

#     def start_container(self):
#         """Start Python container with IPython for code execution."""
#         try:
#             self.container = self.client.containers.get(self.container_name)
#             if self.container.status != 'running':
#                 self.container.start()
#                 print(f"Container {self.container_name} started")
#         except docker.errors.NotFound:
#             # Use python image with scientific libraries
#             self.container = self.client.containers.run(
#                 "python:3.11-slim",
#                 command="tail -f /dev/null",  # Keep container running
#                 stdin_open=True,
#                 tty=False,
#                 detach=True,
#                 name=self.container_name,
#                 volumes={self.data_folder: {'bind': '/data', 'mode': 'ro'}},
#                 working_dir="/workspace",
#                 remove=False
#             )
#             print(f"Container {self.container_name} created")
#             # Install common data science packages and ipython
#             print("Installing packages...")
#             self.container.exec_run("pip install ipython numpy pandas matplotlib seaborn scikit-learn")
#             print(f"Container {self.container_name} ready")
        
#         # Start IPython process
#         self._start_ipython()

#     def _start_ipython(self):
#         """Start an IPython interactive session in the container."""
#         if self.ipython_exec:
#             return  # Already started
        
#         print("Starting IPython session...")
#         # Create exec instance with socket for interactive communication
#         self.ipython_exec = self.client.api.exec_create(
#             self.container.id,
#             "ipython --no-banner --no-confirm-exit --colors=NoColor",
#             stdin=True,
#             tty=True,
#             stdout=True,
#             stderr=True,
#             workdir="/workspace"
#         )
        
#         # Start the exec instance and get socket
#         self.socket = self.client.api.exec_start(
#             self.ipython_exec['Id'],
#             detach=False,
#             tty=True,
#             stream=False,
#             socket=True
#         )
        
#         # Wait for IPython to be ready by reading initial output
#         self._wait_for_prompt()
#         print("IPython session ready")

#     def _wait_for_prompt(self, timeout: float = 5.0):
#         """Wait for IPython prompt to appear."""
#         self.socket._sock.settimeout(0.1)  # Non-blocking with short timeout
#         buffer = ""
#         start_time = time.time()
        
#         while time.time() - start_time < timeout:
#             try:
#                 chunk = self.socket._sock.recv(4096)
#                 print(f"DEBUG: Chunk: {chunk}")
#                 if chunk:
#                     decoded = chunk.decode('utf-8', errors='ignore')
#                     buffer += decoded
#                     # Look for IPython prompt patterns
#                     if 'In [' in buffer:
#                         return buffer
#             except socket.timeout:
#                 # Check if we've seen a prompt
#                 if 'In [' in buffer:
#                     return buffer
#                 continue
#             except Exception as e:
#                 if buffer:  # Return what we have if there's an error
#                     return buffer
#                 break
        
#         return buffer

#     def _parse_output(self, raw_output: str) -> Dict[str, Any]:
#         """Parse IPython output to extract stdout, stderr, and last value."""
#         # Debug output
#         print(f"DEBUG: Raw output from IPython: {repr(raw_output)}")
        
#         lines = raw_output.split('\n')
#         output_lines = []
#         error_lines = []
#         last_value = None
#         in_traceback = False
#         skip_next_prompt = False

#         print(f"DEBUG: Lines: {lines}")
        
#         for line in lines:
#             # Skip the echoed command and prompt lines
#             if re.match(r'^In \[\d+\]:', line):
#                 skip_next_prompt = True
#                 continue
            
#             # Skip the line after In[] prompt (the echoed command)
#             if skip_next_prompt:
#                 skip_next_prompt = False
#                 continue
                
#             # Detect traceback start
#             if 'Traceback (most recent call last):' in line:
#                 in_traceback = True
#                 error_lines.append(line)
#             elif in_traceback:
#                 error_lines.append(line)
#                 # Check for end of traceback by looking for non-indented line
#                 if line and not line.startswith(' ') and not line.startswith('\t') and not 'Error' in line:
#                     in_traceback = False
#             # Check for Out[] which indicates a return value
#             elif re.match(r'^Out\[\d+\]:', line):
#                 # Extract value after the Out[n]: prefix
#                 match = re.match(r'^Out\[\d+\]:\s*(.*)', line)
#                 if match:
#                     last_value = match.group(1)
#             else:
#                 # Regular output - but skip empty lines and prompts
#                 if line.strip() and not line.startswith('In ['):
#                     output_lines.append(line)
        
#         # Clean up output
#         output = '\n'.join(output_lines).strip()
#         error = '\n'.join(error_lines).strip()
        
#         # Try to extract last value from output if not found in Out[]
#         if not last_value and output and not error:
#             # If the output looks like a repr'd value, treat it as last_value
#             potential_value = output.split('\n')[-1].strip()
#             if potential_value and not potential_value.startswith('In ['):
#                 last_value = potential_value
#                 # Remove from output if it's the last value
#                 output_lines = output.split('\n')[:-1]
#                 output = '\n'.join(output_lines).strip()
        
#         return {
#             'output': output,
#             'error': error,
#             'last_value': last_value
#         }

#     def run_code(self, code: str) -> Dict[str, Any]:
#         """Execute Python code in the persistent IPython session."""
#         if not self.container:
#             self.start_container()
        
#         if not self.socket:
#             self._start_ipython()
        
#         print(f"Running code: {code}")
        
#         # Clear any pending output first
#         self.socket._sock.settimeout(0.1)
#         try:
#             while True:
#                 chunk = self.socket._sock.recv(4096)
#                 if not chunk:
#                     break
#         except:
#             pass
        
#         # Send code to IPython
#         # Add newline to execute
#         code_to_send = code.strip() + '\n'
#         bytes_sent = self.socket._sock.sendall(code_to_send.encode('utf-8'))
#         print(f"DEBUG: Sent {len(code_to_send)} bytes to IPython")
        
#         # Read output until we see the next prompt
#         time.sleep(0.2)  # Small delay to let execution start
#         raw_output = self._wait_for_prompt(timeout=10.0)
        
#         # Parse the output
#         result = self._parse_output(raw_output)
#         result['exit_code'] = 0 if not result['error'] else 1
        
#         return result

#     def stop_container(self):
#         """Stop the Python container and close IPython session."""
#         if self.socket:
#             try:
#                 # Send exit command to IPython
#                 self.socket._sock.sendall(b'exit\n')
#                 self.socket.close()
#             except:
#                 pass
#             self.socket = None
#             self.ipython_exec = None
        
#         if self.container:
#             self.container.stop()
#             print(f"Container {self.container_name} stopped")