import aio_pika
import asyncio
import json
import os
import time
import datetime
import logging
import threading
from collections import deque
import os.path
#import nest_asyncio

# Enable nested asyncio for Streamlit compatibility
#nest_asyncio.apply()

class AioPikaConsumer:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AioPikaConsumer, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self, host='localhost', queue_name='message_queue', log_level=logging.INFO):
        """
        Initialize the RabbitMQ consumer with connection parameters.
        
        Args:
            host (str): RabbitMQ server hostname
            queue_name (str): Base name for queue
            log_level: Logging level (default: logging.INFO)
        """
        # Only initialize once due to singleton pattern
        if hasattr(self, '_initialized') and self._initialized:
            return
            
        # Set up logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(log_level)
        
        # Create logs directory if it doesn't exist
        logs_dir = os.path.dirname('logs/rabbit.log')
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        
        # Create file handler for logging to file
        file_handler = logging.FileHandler('logs/rabbit.log')
        file_handler.setLevel(log_level)
        
        # Create formatter and add it to the handler
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Add the file handler to the logger
        self.logger.addHandler(file_handler)
        
        # Prevent logs from propagating to the root logger
        self.logger.propagate = False
        
        # Log initialization
        self.logger.info("Initializing AioPikaConsumer")
        
        # Store connection parameters
        self.host = host
        self.base_queue_name = queue_name
        
        # Exchange name for headers exchange
        self.headers_exchange = 'headers_exchange'
        
        # Maps for header => X relationships
        self.header_to_messages = {}        # Messages for each header (up to 25)
        self.header_to_lock = {}            # Locks for thread-safety per header
        self.header_to_queue_name = {}      # RabbitMQ queue name per header
        self.header_to_consumer_tag = {}    # Consumer tag per header
        self.header_to_connection = {}      # Connection for each header
        self.header_to_channel = {}         # Channel for each header
        self.header_to_queue = {}           # Queue for each header
        self.header_to_is_consuming = {}    # Whether header is consuming
        
        # Initialize event loop
        self.loop = asyncio.new_event_loop()
        
        # Connect to RabbitMQ
        self._connect_all()
        
        # Mark as initialized
        self._initialized = True
        self.logger.info("AioPika Consumer initialized successfully")
    
    def _run_async(self, coro):
        """Run a coroutine in the event loop and return the result."""
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()
    
    def _connect_all(self):
        """Connect to RabbitMQ and set up event loop thread."""
        try:
            # Create and start event loop thread
            self.loop_thread = threading.Thread(target=self._run_event_loop, daemon=True)
            self.loop_thread.start()
            
            # Wait for event loop to start
            time.sleep(0.5)
            
            self.logger.info(f"Connected to RabbitMQ at {self.host}")
        except Exception as e:
            self.logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def _run_event_loop(self):
        """Run the asyncio event loop in a separate thread."""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
    
    async def _connect(self, header):
        """Create a connection for a specific header."""
        try:
            # Create connection
            self.logger.debug(f"Establishing connection for header: {header}")
            connection = await aio_pika.connect_robust(
                host=self.host,
                loop=self.loop
            )
            
            # Create channel
            channel = await connection.channel()
            await channel.set_qos(prefetch_count=1)
            
            # Declare exchange
            exchange = await channel.declare_exchange(
                self.headers_exchange,
                aio_pika.ExchangeType.HEADERS
            )
            
            # Store connection and channel
            self.header_to_connection[header] = connection
            self.header_to_channel[header] = channel
            
            self.logger.debug(f"Connection established for header: {header}")
            return connection, channel, exchange
        except Exception as e:
            self.logger.error(f"Error connecting for header {header}: {e}")
            raise
    
    async def _process_message(self, message, header):
        """Process a message from RabbitMQ."""
        async with message.process():
            try:
                # Parse message body
                body = message.body.decode()
                #message_data = json.loads(body)
                
                # Add received time
                received_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                #message_data["received_at"] = received_time
                
                # Add header if not present
                #if "header" not in message_data:
                    #message_data["header"] = header
                
                # Add to message queue (thread-safe)
                with self.header_to_lock[header]:
                    self.header_to_messages[header].append(body)
                    
                self.logger.info(f"Received message with header {header}, queue size: {len(self.header_to_messages[header])}")
                self.logger.debug(f"Message content: {json.dumps(body)}")
            except Exception as e:
                self.logger.error(f"Error processing message for header {header}: {e}")
    
    async def _setup_consumer(self, header):
        """Set up a consumer for a specific header."""
        try:
            self.logger.debug(f"Setting up consumer for header: {header}")
            # Create connection and channel if they don't exist
            if header not in self.header_to_channel:
                connection, channel, exchange = await self._connect(header)
            else:
                channel = self.header_to_channel[header]
                exchange = await channel.get_exchange(self.headers_exchange)
            
            # Queue name for this header
            queue_name = f"header_{header}_queue"
            self.header_to_queue_name[header] = queue_name
            
            # Declare queue
            queue = await channel.declare_queue(queue_name, exclusive=True)
            
            # Bind queue to exchange with header
            await queue.bind(
                exchange=exchange,
                routing_key="",
                arguments={'x-match': 'all', 'service_id': header}
            )
            
            # Initialize message deque and lock
            if header not in self.header_to_lock:
                self.header_to_lock[header] = threading.Lock()
            
            with self.header_to_lock[header]:
                if header not in self.header_to_messages:
                    self.header_to_messages[header] = deque(maxlen=25)
            
            # Store queue
            self.header_to_queue[header] = queue
            
            self.logger.info(f"Set up consumer for header {header}")
            return queue
        except Exception as e:
            self.logger.error(f"Error setting up consumer for header {header}: {e}")
            raise
    
    async def _start_consuming(self, header):
        """Start consuming messages for a specific header."""
        try:
            self.logger.debug(f"Starting consumption for header: {header}")
            # Set up consumer if not already set up
            if header not in self.header_to_queue:
                queue = await self._setup_consumer(header)
            else:
                queue = self.header_to_queue[header]
            
            # Start consuming
            consumer_tag = await queue.consume(
                lambda message: self._process_message(message, header)
            )
            
            # Store consumer tag
            self.header_to_consumer_tag[header] = consumer_tag
            self.header_to_is_consuming[header] = True
            
            self.logger.info(f"Started consuming for header {header}, tag: {consumer_tag}")
            return True
        except Exception as e:
            self.logger.error(f"Error starting consumption for header {header}: {e}")
            return False
    
    async def _stop_consuming(self, header):
        """Stop consuming messages for a specific header."""
        try:
            if header in self.header_to_queue and header in self.header_to_consumer_tag:
                self.logger.debug(f"Stopping consumption for header: {header}")
                # Get queue and consumer tag
                queue = self.header_to_queue[header]
                consumer_tag = self.header_to_consumer_tag[header]
                
                # Cancel consumer
                await queue.cancel(consumer_tag)
                
                # Update state
                self.header_to_consumer_tag[header] = None
                self.header_to_is_consuming[header] = False
                
                self.logger.info(f"Stopped consuming for header {header}")
                return True
            else:
                self.logger.info(f"Not consuming for header {header}")
                return False
        except Exception as e:
            self.logger.error(f"Error stopping consumption for header {header}: {e}")
            return False
    
    def bind_header(self, header):
        """
        Bind to a specific header and start consuming.
        
        Args:
            header: The header to bind to
            
        Returns:
            True if binding was successful, False otherwise
        """
        try:
            # Check if already bound and consuming
            if header in self.header_to_is_consuming and self.header_to_is_consuming[header]:
                self.logger.info(f"Already consuming for header {header}")
                return True
            
            self.logger.info(f"Binding to header: {header}")
            # Run async function to start consuming
            result = self._run_async(self._start_consuming(header))
            self.logger.info(f"Bind result for header {header}: {'success' if result else 'failure'}")
            return result
        except Exception as e:
            self.logger.error(f"Error binding header {header}: {e}")
            return False
    
    def unbind_header(self, header):
        """
        Unbind from a specific header and stop consuming.
        
        Args:
            header: The header to unbind from
            
        Returns:
            True if unbinding was successful, False otherwise
        """
        try:
            # Check if consuming
            self.logger.info("We have reached the unbind message")
            if header not in self.header_to_is_consuming or not self.header_to_is_consuming[header]:
                self.logger.info(f"Not consuming for header {header}")
                return True
            
            self.logger.info(f"Unbinding from header: {header}")
            # Run async function to stop consuming
            result = self._run_async(self._stop_consuming(header))
            self.logger.info(f"Unbind result for header {header}: {'success' if result else 'failure'}")
            return result
        except Exception as e:
            self.logger.error(f"Error unbinding header {header}: {e}")
            return False
    
    def bind_to_headers(self, headers):
        """
        Bind to multiple headers.
        
        Args:
            headers: List of headers to bind to
            
        Returns:
            List of headers that were successfully bound
        """
        self.logger.info(f"Binding to multiple headers: {headers}")
        successful_binds = []
        for header in headers:
            if self.bind_header(header):
                successful_binds.append(header)
                # Add small delay to avoid overwhelming connection
                time.sleep(0.5)
        self.logger.info(f"Successfully bound to headers: {successful_binds}")
        return successful_binds
    
    def get_message(self, header):
        """
        Get the most recent message for a header.
        
        Args:
            header: The header to get a message for
            
        Returns:
            The most recent message or None
        """
        messages = self.get_messages(header, count=1)
        if messages:
            self.logger.debug(f"Retrieved latest message for header {header}")
            return messages[0]
        self.logger.debug(f"No messages available for header {header}")
        return None
    
    def get_messages(self, header, count=25):
        """
        Get the most recent messages for a header.
        
        Args:
            header: The header to get messages for
            count: Maximum number of messages to return
            
        Returns:
            A list of messages, most recent first
        """
        self.logger.info(f"Getting {count} messages for header {header}")
        if header not in self.header_to_lock:
            self.logger.info(f"No lock for header {header}, returning empty list")
            return []
        
        with self.header_to_lock[header]:
            if header not in self.header_to_messages:
                self.logger.info(f"No messages for header {header}, returning empty list")
                return []
            
            # Get a list of all messages, most recent first
            messages = list(self.header_to_messages[header])

        messages.reverse()  # Most recent first
        
        # Return the requested number of messages
        #result = messages[:count]
        result = '\n'.join(str(item) for item in messages)
        self.logger.info(f"Retrieved {len(messages)} messages for header {header}")
        return result
    
    def clear(self, header=None):
        """
        Clear the message queue for a specific header or all headers.
        
        Args:
            header: Header to clear messages for, or None to clear all
        """
        if header is not None:
            # Clear messages for a specific header
            self.logger.info(f"Clearing messages for header: {header}")
            if header in self.header_to_lock:
                with self.header_to_lock[header]:
                    if header in self.header_to_messages:
                        old_size = len(self.header_to_messages[header])
                        self.header_to_messages[header].clear()
                        self.logger.info(f"Queue cleared for header {header}, removed {old_size} messages")
        else:
            # Clear messages for all headers
            self.logger.info("Clearing messages for all headers")
            for h in list(self.header_to_messages.keys()):
                if h in self.header_to_lock:
                    with self.header_to_lock[h]:
                        old_size = len(self.header_to_messages[h])
                        self.header_to_messages[h].clear()
                        self.logger.info(f"Queue cleared for header {h}, removed {old_size} messages")
    
    async def _stop_all_async(self):
        """Stop all consumers asynchronously."""
        try:
            self.logger.info("Stopping all consumers")
            # Get all active headers
            active_headers = [h for h in self.header_to_is_consuming if self.header_to_is_consuming.get(h)]
            
            # Stop all consumers
            for header in active_headers:
                await self._stop_consuming(header)
            
            # Close all channels and connections
            for header in list(self.header_to_connection.keys()):
                try:
                    if header in self.header_to_channel:
                        self.logger.debug(f"Closing channel for header {header}")
                        await self.header_to_channel[header].close()
                    
                    if header in self.header_to_connection:
                        self.logger.debug(f"Closing connection for header {header}")
                        await self.header_to_connection[header].close()
                except Exception as e:
                    self.logger.error(f"Error closing connection for header {header}: {e}")
            
            self.logger.info("Stopped all consumers")
            return True
        except Exception as e:
            self.logger.error(f"Error stopping all consumers: {e}")
            return False
    
    def stop_all(self):
        """Stop all consumers and close all connections."""
        try:
            self.logger.info("Stopping all consumers and connections")
            result = self._run_async(self._stop_all_async())
            self.logger.info(f"Stop all result: {'success' if result else 'failure'}")
            return result
        except Exception as e:
            self.logger.error(f"Error in stop_all: {e}")
            return False
    
    def stop(self):
        """Alias for stop_all()."""
        self.logger.info("Stop called (alias for stop_all)")
        return self.stop_all()
    
    def __del__(self):
        """Destructor to clean up resources."""
        try:
            self.logger.info("Cleaning up resources in destructor")
            # Stop the event loop
            if hasattr(self, 'loop') and self.loop and self.loop.is_running():
                self.loop.call_soon_threadsafe(self.loop.stop)
            
            # Wait for loop thread to end
            if hasattr(self, 'loop_thread') and self.loop_thread and self.loop_thread.is_alive():
                self.loop_thread.join(timeout=2.0)
            
            self.logger.info("AioPikaConsumer cleanup complete")
        except Exception as e:
            if hasattr(self, 'logger'):
                self.logger.error(f"Error in destructor: {e}")
    
    def get_all_service_ids(self):
        """
        Get a set of all service IDs (headers) that are being monitored.
        
        Returns:
            set: A set containing all service IDs (headers) that have been bound
        """
        self.logger.debug("Retrieving all service IDs")
        
        # Create a set of all headers from the message dictionary
        service_ids = set(self.header_to_messages.keys())
        
        # Log the result
        #self.logger.info(f"Retrieved {len(service_ids)} service IDs")
        #self.logger.debug(f"Service IDs: {service_ids}")
        
        return service_ids