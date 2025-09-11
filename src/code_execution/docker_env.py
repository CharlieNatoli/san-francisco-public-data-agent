"""
Test API Connector for demonstration purposes.
""" 
from typing import Any, Dict



import docker 
import os
from jupyter_client import KernelManager 

class JupyterPythonSandbox(object):
    def __init__(self, data_folder: str = "./data", container_name: str = "python-sandbox"):
        self.client = docker.from_env()
        self.container_name = container_name
        self.data_folder = os.path.abspath(data_folder)
        self.container = None
        self.kernel_manager = None
        self.kernel_client = None
        print(f"JupyterPythonSandbox initialized with data folder: {self.data_folder} and container name: {self.container_name}")

    def start_container(self):
        """Start container with Jupyter kernel."""
        try:
            self.container = self.client.containers.get(self.container_name)
            if self.container.status != 'running':
                self.container.start()
                print(f"Container {self.container_name} started")
        except docker.errors.NotFound:
            # Use jupyter image which has everything we need
            self.container = self.client.containers.run(
                "jupyter/scipy-notebook:latest",
                command="start-notebook.sh --NotebookApp.token='' --NotebookApp.password=''",
                stdin_open=True,
                tty=False,
                detach=True,
                name=self.container_name,
                volumes={self.data_folder: {'bind': '/data', 'mode': 'ro'}},
                working_dir="/workspace",
                ports={'8888/tcp': 8888},
                remove=False
            )
            print(f"Container {self.container_name} started")
        # Start kernel manager
        self.kernel_manager = KernelManager()
        self.kernel_manager.start_kernel()
        self.kernel_client = self.kernel_manager.client()
        self.kernel_client.start_channels()

        # Wait for kernel to be ready
        self.kernel_client.wait_for_ready()

    def stop_container(self):
        """Stop container with Jupyter kernel."""
        self.kernel_manager.shutdown_kernel()
        self.container.stop()
        print(f"Container {self.container_name} stopped")

    def run_code(self, code: str) -> Dict[str, Any]:
        """Execute code in the Jupyter kernel."""
        if not self.kernel_client:
            self.start_container()
        print(f"Running code: {code}")
        # Execute the code
        msg_id = self.kernel_client.execute(code)

        # Collect results
        output = []
        error = []
        last_value = None

        while True:
            try:
                msg = self.kernel_client.get_iopub_msg(timeout=10)
                msg_type = msg['msg_type']
                content = msg['content']

                if msg_type == 'stream':
                    output.append(content['text'])
                elif msg_type == 'error':
                    error.append('\n'.join(content['traceback']))
                elif msg_type == 'execute_result':
                    last_value = content['data'].get('text/plain', '')
                elif msg_type == 'status' and content['execution_state'] == 'idle':
                    break

            except TimeoutError:
                break

        return {
            'output': ''.join(output),
            'error': '\n'.join(error),
            'last_value': last_value
        }

# class TestAPIConnector:
#     """
#     A test API connector that manages connection lifecycle.
#     """
    
#     def __init__(self):
#         self.is_connected = False
#         self._session = None
        
#     async def connect(self) -> None:
#         """
#         Establish connection to the API.
#         """
#         if self.is_connected:
#             return
            
#         # Simulate connection setup
#         await asyncio.sleep(0.1)
#         self.is_connected = True
#         self._session = {"connected_at": asyncio.get_event_loop().time()}
#         print("TestAPIConnector: Connected")
        
#     def connect_sync(self) -> None:
#         """
#         Synchronous version of connect for non-async usage.
#         """
#         if self.is_connected:
#             return
            
#         # Simulate connection setup
#         self.is_connected = True
#         self._session = {"connected_at": "sync_connection"}
#         print("TestAPIConnector: Connected (sync)")
        
#     async def make_api_call(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         """
#         Make an API call through this connector.
        
#         Args:
#             endpoint: The API endpoint to call
#             data: Optional data to send with the request
            
#         Returns:
#             API response as dictionary
            
#         Raises:
#             RuntimeError: If not connected
#         """
#         if not self.is_connected:
#             raise RuntimeError("API connector is not connected. Call connect() first.")
            
#         # Simulate API call
#         await asyncio.sleep(0.05)
        
#         return {
#             "endpoint": endpoint,
#             "data": data,
#             "status": "success",
#             "response": f"Mock response from {endpoint}",
#             "session_info": self._session
#         }
        
#     def make_api_call_sync(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         """
#         Synchronous version of make_api_call.
        
#         Args:
#             endpoint: The API endpoint to call
#             data: Optional data to send with the request
            
#         Returns:
#             API response as dictionary
            
#         Raises:
#             RuntimeError: If not connected
#         """
#         if not self.is_connected:
#             raise RuntimeError("API connector is not connected. Call connect() first.")
            
#         return {
#             "endpoint": endpoint,
#             "data": data,
#             "status": "success",
#             "response": f"Mock response from {endpoint}",
#             "session_info": self._session
#         }
        
#     async def close(self) -> None:
#         """
#         Close the connection and clean up resources.
#         """
#         if not self.is_connected:
#             return
            
#         # Simulate cleanup
#         await asyncio.sleep(0.05)
#         self.is_connected = False
#         self._session = None
#         print("TestAPIConnector: Disconnected")
        
#     def close_sync(self) -> None:
#         """
#         Synchronous version of close.
#         """
#         if not self.is_connected:
#             return
            
#         self.is_connected = False
#         self._session = None
#         print("TestAPIConnector: Disconnected (sync)")
        
#     def __enter__(self):
#         """Context manager entry."""
#         self.connect_sync()
#         return self
        
#     def __exit__(self, exc_type, exc_val, exc_tb):
#         """Context manager exit."""
#         self.close_sync()