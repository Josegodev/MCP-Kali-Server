#!/usr/bin/env python3
"""
Kali Linux Tools API Server

This script connects the MCP AI agent to Kali Linux terminal and API Server.
Provides comprehensive penetration testing capabilities via standardized API.

Some of the code here was inspired from https://github.com/whit3rabbit0/project_astro
"""

import argparse
import logging
import os
import signal
import sys
from flask import Flask

# Import configuration and modules
from core.config import API_HOST, API_PORT, DEBUG_MODE, SAFE_LAB, TEST_MODE, VERSION, logger
from api.routes import setup_routes
from core.docker_manager import docker_manager


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    
    # Stop Docker container if in test mode
    test_mode = os.environ.get("TEST_MODE", "0").lower() in ("1", "true", "yes", "y")
    if test_mode and docker_manager.is_running:
        logger.info("Stopping Docker test container...")
        docker_manager.stop_container()
    
    # Clean up active sessions
    from core.config import active_sessions, active_ssh_sessions
    
    logger.info("Cleaning up active reverse shell sessions...")
    for session_id, manager in list(active_sessions.items()):
        try:
            manager.stop()
            logger.info(f"Stopped reverse shell session: {session_id}")
        except Exception as e:
            logger.error(f"Error stopping reverse shell session {session_id}: {e}")
    
    logger.info("Cleaning up active SSH sessions...")
    for session_id, manager in list(active_ssh_sessions.items()):
        try:
            manager.stop()
            logger.info(f"Stopped SSH session: {session_id}")
        except Exception as e:
            logger.error(f"Error stopping SSH session {session_id}: {e}")
    
    logger.info("Shutdown complete")
    sys.exit(0)


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    
    # Setup all API routes
    setup_routes(app)
    
    return app


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Run the Kali Linux API Server")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--test", action="store_true", help="Enable test mode (starts Docker container automatically)")
    parser.add_argument("--port", type=int, default=API_PORT, help=f"Port for the API server (default: {API_PORT})")
    return parser.parse_args()


def main():
    """Main entry point for the application."""
    # Setup working directory in tmp to avoid polluting git repository
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tmp_dir = os.path.join(project_root, "tmp")
    
    # Create tmp directory if it doesn't exist, fallback to user home if permission denied
    if not os.path.exists(tmp_dir):
        try:
            os.makedirs(tmp_dir)
            logger.info(f"📁 Created temporary working directory: {tmp_dir}")
        except PermissionError:
            # Fallback to user home directory
            import tempfile
            user_tmp_dir = os.path.join(os.path.expanduser("~"), ".mcp-kali-server", "tmp")
            logger.warning(f"⚠️  Permission denied creating {tmp_dir}")
            logger.info(f"📁 Using fallback directory: {user_tmp_dir}")
            if not os.path.exists(user_tmp_dir):
                os.makedirs(user_tmp_dir, exist_ok=True)
            tmp_dir = user_tmp_dir
    
    # Change to tmp directory
    os.chdir(tmp_dir)
    logger.info(f"📂 Working directory set to: {os.getcwd()}")
    logger.info("💡 All file operations will use this directory unless absolute paths are specified")
    
    # Parse command line arguments
    args = parse_args()
    
    # Set configuration from command line arguments
    global API_PORT, DEBUG_MODE
    from core.config import TEST_MODE as config_test_mode
    
    if args.debug:
        DEBUG_MODE = True
        os.environ["DEBUG_MODE"] = "1"
        logger.setLevel(logging.DEBUG)
    
    TEST_MODE = config_test_mode
    if args.test:
        TEST_MODE = True
        os.environ["TEST_MODE"] = "1"
        logger.info("Test mode enabled - Docker container will be managed automatically")
    
    if args.port != API_PORT:
        API_PORT = args.port
    
    # Setup signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start Docker container if in test mode
    if TEST_MODE:
        logger.info("🐳 Starting Docker test environment...")
        if not docker_manager.check_docker_available():
            logger.error("❌ Docker is not available. Please ensure Docker is installed and running.")
            logger.error("")
            logger.error("Quick fix commands:")
            logger.error("  sudo systemctl start docker")
            logger.error("  sudo usermod -aG docker $USER  # then logout/login")
            logger.error("")
            sys.exit(1)
        
        if not docker_manager.start_container():
            logger.error("❌ Failed to start Docker container. Exiting.")
            sys.exit(1)
    
    # Create Flask application
    app = create_app()
    
    logger.info("="*60)
    logger.info(f"Kali Linux Tools API Server v{VERSION}")
    logger.info("="*60)
    server_host = os.environ.get("SAFE_LAB_BIND_HOST", "127.0.0.1") if SAFE_LAB else API_HOST

    logger.info(f"Starting server on {server_host}:{API_PORT}")
    logger.info(f"Debug mode: {DEBUG_MODE}")
    logger.info(f"Test mode: {TEST_MODE}")
    logger.info(f"Safe lab mode: {SAFE_LAB}")
    
    # Display network interfaces
    from core.config import display_network_interfaces
    display_network_interfaces(test_mode=TEST_MODE)
    
    if TEST_MODE:
        logger.info("🐳 Docker test container is running:")
        logger.info("   - SSH: localhost:2222 (testuser:testpass)")
        logger.info("   - Web: localhost:8080 (Apache2 with vulnerable PHP apps)")
        logger.info("   - Reverse shell ports: 4444, 4445")
    logger.info("Available modules:")
    if SAFE_LAB:
        logger.info("  - SSH Manager: disabled by SAFE_LAB")
        logger.info("  - Reverse Shell Manager: disabled by SAFE_LAB")
        logger.info("  - Command execution: shell metacharacters and interactive commands are blocked")
        logger.info("  - Command timeouts: capped at 30 seconds")
    else:
        logger.info("  - SSH Manager: SSH session management")
        logger.info("  - Reverse Shell Manager: Reverse shell handling")
    logger.info("  - Kali Tools: Network scanning and penetration testing tools")
    logger.info("  - File Operations: File upload/download operations")
    logger.info("  - API Routes: RESTful API endpoints")
    if TEST_MODE:
        logger.info("  - Docker Manager: Test container lifecycle management")
    logger.info("="*60)
    
    try:
        # Start the Flask server
        app.run(host=server_host, port=API_PORT, debug=DEBUG_MODE)
    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
        signal_handler(signal.SIGINT, None)
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        if TEST_MODE and docker_manager.is_running:
            logger.info("Stopping Docker container due to error...")
            docker_manager.stop_container()
        sys.exit(1)


if __name__ == "__main__":
    main()
