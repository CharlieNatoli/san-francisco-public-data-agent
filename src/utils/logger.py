"""
Simple logging utility for controlling verbosity in the agent.
"""
import sys

def log(message: str, verbose: bool = True):
    """
    Print a message if verbose is True.
    
    Args:
        message: The message to print
        verbose: Whether to print the message (default True)
    """
    if verbose:
        print(message, file=sys.stdout, flush=True)