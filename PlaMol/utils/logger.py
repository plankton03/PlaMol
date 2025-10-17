"""
PlaMol Application Logger

A simplified logging system for the PlaMol application with:
- General scoping (no agent-specific loggers)
- LLM message logging for long texts
- Optimized formatting for console and file output
- Global logger instance
"""

import os
import sys
import logging
import logging.handlers
from datetime import datetime
from typing import Optional, Dict, Any, Union, List
from pathlib import Path
import textwrap

# Import configuration system
from ..config import get_logging_config


class PlaMolLogger:
    """Simplified logger for PlaMol application with optimized formatting."""
    
    def __init__(
        self,
        name: str = "plamol",
        log_level: Optional[str] = None,
        log_to_file: Optional[bool] = None,
        log_to_console: Optional[bool] = None,
        log_dir: Optional[str] = None,
        max_file_size: Optional[int] = None,
        backup_count: Optional[int] = None,
        console_width: int = 120,
        file_width: int = 200
    ):
        """
        Initialize the PlaMol logger.
        
        Args:
            name: Logger name
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) - if None, uses config
            log_to_file: Whether to log to file - if None, uses config
            log_to_console: Whether to log to console - if None, uses config
            log_dir: Directory for log files - if None, uses config
            max_file_size: Maximum size of log files before rotation - if None, uses config
            backup_count: Number of backup files to keep - if None, uses config
            console_width: Maximum width for console output
            file_width: Maximum width for file output
        """
        self.name = name
        self.console_width = console_width
        self.file_width = file_width
        
        # Get configuration from config system
        try:
            config = get_logging_config()
            
            # Use config values if not provided
            self.log_level = getattr(logging, (log_level or config.level).upper(), logging.INFO)
            self.log_to_file = log_to_file if log_to_file is not None else config.log_to_file
            self.log_to_console = log_to_console if log_to_console is not None else config.log_to_console
            self.log_dir = log_dir or config.log_dir
            self.max_file_size = max_file_size if max_file_size is not None else config.max_file_size
            self.backup_count = backup_count if backup_count is not None else config.backup_count
            
        except Exception as e:
            # Fallback to defaults if config loading fails
            print(f"Warning: Failed to load logging config: {e}. Using defaults.")
            self.log_level = getattr(logging, (log_level or "INFO").upper(), logging.INFO)
            self.log_to_file = log_to_file if log_to_file is not None else True
            self.log_to_console = log_to_console if log_to_console is not None else True
            self.log_dir = log_dir
            self.max_file_size = max_file_size if max_file_size is not None else 10 * 1024 * 1024
            self.backup_count = backup_count if backup_count is not None else 5
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(self.log_level)
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Set up log directory
        if self.log_dir is None:
            self.log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".logs")
        
        self.log_dir = Path(self.log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Console handler with compact formatting
        if self.log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(self.log_level)
            console_formatter = PlaMolConsoleFormatter(self.console_width)
            console_handler.setFormatter(console_formatter)
            self.logger.addHandler(console_handler)
        
        # File handler with detailed formatting
        if self.log_to_file:
            log_file = self.log_dir / f"{name}.log"
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=self.max_file_size,
                backupCount=self.backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(self.log_level)
            file_formatter = PlaMolFileFormatter(self.file_width)
            file_handler.setFormatter(file_formatter)
            self.logger.addHandler(file_handler)
            
            # Separate error log file
            error_log_file = self.log_dir / f"{name}_errors.log"
            error_handler = logging.handlers.RotatingFileHandler(
                error_log_file,
                maxBytes=self.max_file_size,
                backupCount=self.backup_count,
                encoding='utf-8'
            )
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(file_formatter)
            self.logger.addHandler(error_handler)
        
    def debug(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, scope, **kwargs)
    
    def info(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log info message."""
        self._log(logging.INFO, message, scope, **kwargs)
    
    def warning(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, scope, **kwargs)
    
    def warn(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log warning message (alias for warning)."""
        self.warning(message, scope, **kwargs)
    
    def error(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log error message."""
        self._log(logging.ERROR, message, scope, **kwargs)
    
    def critical(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, message, scope, **kwargs)
    
    def exception(self, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Log exception with traceback."""
        self._log(logging.ERROR, message, scope, exc_info=True, **kwargs)
    
    def log_llm_message(
        self,
        message_type: str, 
        content: str, 
        scope: Optional[str] = None,
        model: Optional[str] = None,
        tokens: Optional[int] = None,
        **kwargs
    ) -> None:
        """
        Log LLM messages with special formatting for long text content.
        
        Args:
            message_type: Type of message (e.g., 'input', 'output', 'system', 'user')
            content: The message content
            scope: Optional scope for the message
            model: Optional model name
            tokens: Optional token count
        """
        # Create a structured message for LLM content
        llm_info = {
            'type': 'llm_message',
            'message_type': message_type,
            'content': content,
            'model': model,
            'tokens': tokens
        }
        
        # Log with special formatting
        self._log(logging.INFO, f"LLM {message_type.upper()}", scope=scope, **llm_info)
    
    def _log(self, level: int, message: str, scope: Optional[str] = None, **kwargs) -> None:
        """Internal logging method with scope support."""
        # Add scope to extra data
        extra = kwargs.copy()
        if scope:
            extra['scope'] = scope
        
        # Add timestamp
        extra['timestamp'] = datetime.now().isoformat()
        
        self.logger.log(level, message, extra=extra)
    
    def set_level(self, level: str) -> None:
        """Set the logging level."""
        self.log_level = getattr(logging, level.upper(), logging.INFO)
        self.logger.setLevel(self.log_level)
        for handler in self.logger.handlers:
            handler.setLevel(self.log_level)
    

class PlaMolConsoleFormatter(logging.Formatter):
    """Console formatter optimized for readability with width constraints."""
    
    def __init__(self, max_width: int = 120):
        super().__init__()
        self.max_width = max_width
    
    def format(self, record):
        # Extract basic info
        timestamp = datetime.fromtimestamp(record.created).strftime("%H:%M:%S")
        level = record.levelname[:4]  # DEBUG, INFO, WARN, ERRO, CRIT
        scope = getattr(record, 'scope', '')
        message = record.getMessage()
        
        # Handle LLM messages specially
        if hasattr(record, 'type') and record.type == 'llm_message':
            return self._format_llm_message(record, timestamp, level, scope)
        
        # Regular message formatting
        if scope:
            scope_part = f"[{scope}]"
        else:
            scope_part = ""
        
        # Create compact format
        parts = [timestamp, level, scope_part, message]
        formatted = " | ".join(filter(None, parts))
        
        # Truncate if too long
        if len(formatted) > self.max_width:
            formatted = formatted[:self.max_width-3] + "..."
        
        return formatted
    
    def _format_llm_message(self, record, timestamp: str, level: str, scope: str):
        """Format LLM messages with special handling for long content."""
        message_type = getattr(record, 'message_type', 'unknown')
        content = getattr(record, 'content', '')
        model = getattr(record, 'model', '')
        tokens = getattr(record, 'tokens', None)
        
        # Build header
        scope_part = f"[{scope}]" if scope else ""
        model_part = f"({model})" if model else ""
        token_part = f"({tokens}t)" if tokens else ""
        
        header = f"{timestamp} | {level} | {scope_part} | LLM {message_type.upper()} {model_part} {token_part}"
        
        # Truncate content for console
        if len(content) > 200:
            content = content[:200] + "..."
        
        # Wrap content
        wrapped_content = textwrap.fill(
            content, 
            width=self.max_width - len(header) - 10,
            initial_indent="  ",
            subsequent_indent="  "
        )
        
        return f"{header}\n{wrapped_content}"


class PlaMolFileFormatter(logging.Formatter):
    """File formatter with detailed information and better handling of long content."""
    
    def __init__(self, max_width: int = 200):
        super().__init__()
        self.max_width = max_width
    
    def format(self, record):
        # Extract detailed info
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        level = record.levelname
        scope = getattr(record, 'scope', '')
        func_name = record.funcName
        line_no = record.lineno
        message = record.getMessage()
        
        # Handle LLM messages specially
        if hasattr(record, 'type') and record.type == 'llm_message':
            return self._format_llm_message(record, timestamp, level, scope, func_name, line_no)
        
        # Regular message formatting
        scope_part = f"[{scope}]" if scope else ""
        
        # Create detailed format
        header = f"{timestamp} | {level:8} | {scope_part} | {func_name}:{line_no}"
        formatted = f"{header} | {message}"
        
        # Wrap if too long
        if len(formatted) > self.max_width:
            wrapped = textwrap.fill(
                formatted,
                width=self.max_width,
                initial_indent="",
                subsequent_indent="  "
            )
            return wrapped
        
        return formatted
    
    def _format_llm_message(self, record, timestamp: str, level: str, scope: str, func_name: str, line_no: int):
        """Format LLM messages with full content for file logging."""
        message_type = getattr(record, 'message_type', 'unknown')
        content = getattr(record, 'content', '')
        model = getattr(record, 'model', '')
        tokens = getattr(record, 'tokens', None)
        
        # Build detailed header
        scope_part = f"[{scope}]" if scope else ""
        model_part = f"Model: {model}" if model else ""
        token_part = f"Tokens: {tokens}" if tokens else ""
        
        header = f"{timestamp} | {level:8} | {scope_part} | {func_name}:{line_no} | LLM {message_type.upper()}"
        if model_part or token_part:
            header += f" | {model_part} {token_part}".strip()
        
        # Format content with proper indentation
        if content:
            # Split content into lines and indent each
            content_lines = content.split('\n')
            formatted_content = []
            for line in content_lines:
                if line.strip():  # Skip empty lines
                    wrapped_line = textwrap.fill(
                        line,
                        width=self.max_width - 4,  # Account for indentation
                        initial_indent="  ",
                        subsequent_indent="  "
                    )
                    formatted_content.append(wrapped_line)
                else:
                    formatted_content.append("")
            
            content_formatted = "\n".join(formatted_content)
            return f"{header}\n{content_formatted}"
        else:
            return header


# Global logger instance
_default_logger = None

def get_logger(
    name: Optional[str] = None,
    log_level: Optional[str] = None,
    **kwargs
) -> PlaMolLogger:
    """
    Get or create a PlaMol logger instance.
    This is the main entry point for logging in the application.
    
    Args:
        name: Logger name (defaults to 'plamol')
        log_level: Logging level (overrides config if provided)
        **kwargs: Additional arguments passed to PlaMolLogger
        
    Returns:
        PlaMolLogger instance
    """
    global _default_logger
    
    if name is None:
        name = "plamol"
    
    # Check for environment variable override (takes precedence over config)
    if log_level is None:
        log_level = os.getenv("PLAMOL_LOG_LEVEL")
    
    # Return default logger if no specific name requested
    if name == "plamol" and _default_logger is not None:
        return _default_logger
    
    # Create new logger (will use config by default)
    logger = PlaMolLogger(name=name, log_level=log_level, **kwargs)
    
    # Set as default if it's the main logger
    if name == "plamol":
        _default_logger = logger
    
    return logger


def configure_logging_from_env() -> None:
    """Configure logging based on environment variables (overrides config)."""
    # Environment variables take precedence over config
    log_level = os.getenv("PLAMOL_LOG_LEVEL")
    log_to_file = os.getenv("PLAMOL_LOG_TO_FILE")
    log_to_console = os.getenv("PLAMOL_LOG_TO_CONSOLE")
    log_dir = os.getenv("PLAMOL_LOG_DIR")
    
    # Convert string values to appropriate types
    env_overrides = {}
    if log_level is not None:
        env_overrides['log_level'] = log_level
    if log_to_file is not None:
        env_overrides['log_to_file'] = log_to_file.lower() == "true"
    if log_to_console is not None:
        env_overrides['log_to_console'] = log_to_console.lower() == "true"
    if log_dir is not None:
        env_overrides['log_dir'] = log_dir
    
    # Update default logger configuration
    global _default_logger
    _default_logger = get_logger(**env_overrides)


# Convenience functions for quick logging using the global logger
def debug(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log debug message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.debug(message, scope, **kwargs)

def info(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log info message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.info(message, scope, **kwargs)

def warning(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log warning message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.warning(message, scope, **kwargs)

def warn(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log warning message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.warn(message, scope, **kwargs)

def error(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log error message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.error(message, scope, **kwargs)

def critical(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log critical message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.critical(message, scope, **kwargs)

def exception(message: str, scope: Optional[str] = None, **kwargs) -> None:
    """Log exception with traceback using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.exception(message, scope, **kwargs)

def log_llm_message(
    message_type: str, 
    content: str, 
    scope: Optional[str] = None,
    model: Optional[str] = None,
    tokens: Optional[int] = None,
    **kwargs
) -> None:
    """Log LLM message using default logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    _default_logger.log_llm_message(message_type, content, scope, model, tokens, **kwargs)


# Initialize logging from environment variables on import
configure_logging_from_env()

# Create a default llm_logger instance for backward compatibility
llm_logger = get_logger()