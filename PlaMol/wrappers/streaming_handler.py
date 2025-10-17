"""
Streaming Handlers for LLM Wrappers

This module provides a flexible streaming handler system that allows custom
processing of streaming responses from LLM APIs.
"""

from abc import ABC, abstractmethod
from typing import Optional, Callable, List
import sys
from ..utils.logger import get_logger, log_llm_message


class StreamingHandler(ABC):
    """Base class for streaming handlers."""
    
    @abstractmethod
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Called when the LLM starts generating."""
        pass
    
    @abstractmethod
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Called when a new token is received."""
        pass
    
    @abstractmethod
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Called when the LLM finishes generating."""
        pass
    
    @abstractmethod
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Called when an error occurs."""
        pass


class ConsoleStreamingHandler(StreamingHandler):
    """
    Handler that prints tokens to console in real-time.
    
    Args:
        prefix: Optional prefix to print before streaming starts
        suffix: Optional suffix to print after streaming ends
        flush: Whether to flush output after each token (default: True)
    """
    
    def __init__(
        self, 
        prefix: str = "", 
        suffix: str = "\n",
        flush: bool = True
    ):
        self.prefix = prefix
        self.suffix = suffix
        self.flush = flush
        self.logger = get_logger()
    
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Print prefix when streaming starts."""
        if self.prefix:
            print(self.prefix, end='', flush=self.flush)
        self.logger.info(f"Console streaming started for model: {model}", scope="streaming_handler")
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Print token to console."""
        print(token, end='', flush=self.flush)
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Print suffix when streaming ends."""
        if self.suffix:
            print(self.suffix, end='', flush=self.flush)
        self.logger.info(
            f"Console streaming completed. Total length: {len(response)} characters",
            scope="streaming_handler"
        )
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Print error message."""
        print(f"\n[Error: {error}]", file=sys.stderr)
        self.logger.error(f"Streaming error: {error}", scope="streaming_handler")


class CallbackStreamingHandler(StreamingHandler):
    """
    Handler that calls custom callback functions for each event.
    
    Args:
        on_start: Optional callback for when streaming starts
        on_token: Optional callback for each new token
        on_end: Optional callback for when streaming ends
        on_error: Optional callback for errors
    """
    
    def __init__(
        self,
        on_start: Optional[Callable[[str, List[dict]], None]] = None,
        on_token: Optional[Callable[[str], None]] = None,
        on_end: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None
    ):
        self.on_start_callback = on_start
        self.on_token_callback = on_token
        self.on_end_callback = on_end
        self.on_error_callback = on_error
        self.logger = get_logger()
    
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Call start callback."""
        if self.on_start_callback:
            self.on_start_callback(model, messages)
        self.logger.info(f"Callback streaming started for model: {model}", scope="streaming_handler")
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Call token callback."""
        if self.on_token_callback:
            self.on_token_callback(token)
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Call end callback."""
        if self.on_end_callback:
            self.on_end_callback(response)
        self.logger.info("Callback streaming completed", scope="streaming_handler")
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Call error callback."""
        if self.on_error_callback:
            self.on_error_callback(error)
        self.logger.error(f"Streaming error: {error}", scope="streaming_handler")


class AccumulatorStreamingHandler(StreamingHandler):
    """
    Handler that accumulates tokens and provides the complete response.
    This is the default handler used when no handler is specified.
    
    Attributes:
        tokens: List of received tokens
        complete_response: The complete accumulated response
    """
    
    def __init__(self):
        self.tokens: List[str] = []
        self.complete_response: str = ""
        self.logger = get_logger()
    
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Reset accumulator when streaming starts."""
        self.tokens = []
        self.complete_response = ""
        self.logger.info(f"Accumulator streaming started for model: {model}", scope="streaming_handler")
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Accumulate token."""
        self.tokens.append(token)
        self.complete_response += token
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Log completion."""
        self.complete_response = response
        self.logger.info(
            f"Accumulator streaming completed. Total tokens: {len(self.tokens)}, "
            f"Total length: {len(response)} characters",
            scope="streaming_handler"
        )
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Log error."""
        self.logger.error(f"Streaming error: {error}", scope="streaming_handler")
    
    def get_response(self) -> str:
        """Get the complete accumulated response."""
        return self.complete_response


class LoggingStreamingHandler(StreamingHandler):
    """
    Handler that logs streaming events using the PlaMol logging system.
    
    Args:
        scope: Logging scope to use
        log_tokens: Whether to log individual tokens (can be verbose)
        log_interval: If log_tokens is True, log every N tokens
    """
    
    def __init__(
        self, 
        scope: str = "streaming_handler",
        log_tokens: bool = False,
        log_interval: int = 10
    ):
        self.scope = scope
        self.log_tokens = log_tokens
        self.log_interval = log_interval
        self.token_count = 0
        self.logger = get_logger()
    
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Log streaming start."""
        self.token_count = 0
        self.logger.info(
            f"Streaming started for model: {model} with {len(messages)} messages",
            scope=self.scope
        )
        # Log messages using LLM message logging
        for msg in messages:
            log_llm_message(
                message_type=msg.get('role', 'unknown'),
                content=str(msg.get('content', '')),
                scope=self.scope,
                model=model
            )
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Optionally log tokens."""
        self.token_count += 1
        if self.log_tokens and self.token_count % self.log_interval == 0:
            self.logger.debug(
                f"Received {self.token_count} tokens",
                scope=self.scope
            )
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Log streaming completion."""
        model = kwargs.get('model', 'unknown')
        duration = kwargs.get('duration', 0)
        
        # Log the complete response using LLM message logging
        log_llm_message(
            message_type="output",
            content=response,
            scope=self.scope,
            model=model
        )
        
        self.logger.info(
            f"Streaming completed. Total tokens: {self.token_count}, "
            f"Total length: {len(response)} characters, Duration: {duration:.2f}s",
            scope=self.scope
        )
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Log error."""
        self.logger.error(
            f"Streaming error after {self.token_count} tokens: {error}",
            scope=self.scope
        )


class CompositeStreamingHandler(StreamingHandler):
    """
    Handler that combines multiple handlers.
    
    This allows you to use multiple handlers simultaneously,
    for example: logging + console output + custom callback.
    
    Args:
        handlers: List of StreamingHandler instances to combine
    """
    
    def __init__(self, handlers: List[StreamingHandler]):
        self.handlers = handlers
        self.logger = get_logger()
    
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Call on_llm_start for all handlers."""
        for handler in self.handlers:
            try:
                handler.on_llm_start(model, messages)
            except Exception as e:
                self.logger.error(
                    f"Error in handler {handler.__class__.__name__}.on_llm_start: {e}",
                    scope="streaming_handler"
                )
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Call on_llm_new_token for all handlers."""
        for handler in self.handlers:
            try:
                handler.on_llm_new_token(token, **kwargs)
            except Exception as e:
                self.logger.error(
                    f"Error in handler {handler.__class__.__name__}.on_llm_new_token: {e}",
                    scope="streaming_handler"
                )
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Call on_llm_end for all handlers."""
        for handler in self.handlers:
            try:
                handler.on_llm_end(response, **kwargs)
            except Exception as e:
                self.logger.error(
                    f"Error in handler {handler.__class__.__name__}.on_llm_end: {e}",
                    scope="streaming_handler"
                )
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Call on_llm_error for all handlers."""
        for handler in self.handlers:
            try:
                handler.on_llm_error(error, **kwargs)
            except Exception as e:
                self.logger.error(
                    f"Error in handler {handler.__class__.__name__}.on_llm_error: {e}",
                    scope="streaming_handler"
                )

