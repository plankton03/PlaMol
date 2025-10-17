"""
Groq LLM Wrapper

This module provides a LangChain-compatible wrapper for Groq LLM API.
It handles message conversion and provides a consistent interface for Groq models.
"""

import os
import time
from typing import List, Optional, Any, Dict
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.outputs import LLMResult, Generation
from pydantic import Field
from groq import Groq

# Import configuration system
from ..config import get_llm_config
from ..utils.logger import PlaMolLogger, get_logger, log_llm_message
from .streaming_handler import StreamingHandler, LoggingStreamingHandler


class GroqWrapper(BaseLanguageModel):
    """LangChain-compatible wrapper for Groq LLM API."""
    
    model_name: str = Field(default="llama-3.1-8b-instant")
    temperature: float = Field(default=0.1)
    max_tokens: Optional[int] = Field(default=None)
    stream: bool = Field(default=False)
    streaming_handler: Optional[StreamingHandler] = Field(default=None, exclude=True)
    client: Any = Field(default=None, exclude=True)  # exclude from serialization
    logger: PlaMolLogger = Field(default=None)
    scope: str = Field(default="groq_wrapper")
    
    def __init__(
        self, 
        model_name: str = "llama-3.1-8b-instant", 
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        streaming_handler: Optional[StreamingHandler] = None,
        logger: Optional[PlaMolLogger] = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = stream
        self.streaming_handler = streaming_handler
        
        # Initialize logger
        self.logger = logger if logger is not None else get_logger(self.scope)
        
        # Log initialization
        handler_type = streaming_handler.__class__.__name__ if streaming_handler else "None"
        self.logger.info(
            f"Initializing GroqWrapper with model: {model_name}, temperature: {temperature}, "
            f"max_tokens: {max_tokens}, stream: {stream}, streaming_handler: {handler_type}",
            scope="groq_wrapper"
        )
        
        # Get Groq configuration from config system
        try:
            groq_config = get_llm_config("groq")
            api_key = groq_config.api_key
            base_url = groq_config.base_url
            
            # Use config values if not provided
            if self.max_tokens is None:
                self.max_tokens = groq_config.max_tokens
                
            self.logger.info(
                f"Configuration loaded successfully. Base URL: {base_url or 'default'}",
                scope="groq_wrapper"
            )
                
        except Exception as e:
            self.logger.error(f"Failed to load Groq configuration: {e}", scope="groq_wrapper")
            raise ValueError(f"Failed to load Groq configuration: {e}")
        
        if not api_key:
            self.logger.error("Groq API key not found in configuration", scope="groq_wrapper")
            raise ValueError("Groq API key not found in configuration")
        
        # Initialize Groq client
        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
            
        try:
            self.client = Groq(**client_kwargs)
            self.logger.info(
                f"Groq client initialized successfully with base URL: {base_url or 'default'}",
                scope="groq_wrapper"
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize Groq client: {e}", scope="groq_wrapper")
            raise

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate response from Groq API."""
        
        start_time = time.time()
        
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'groq_wrapper')
        
        # Log request details
        self.logger.info(
            f"Starting Groq API request with {len(messages)} messages, temperature: {self.temperature}, max_tokens: {self.max_tokens}",
            scope=scope
        )
        
        # Convert LangChain messages to Groq format
        groq_messages = []
        for i, msg in enumerate(messages):
            # Map LangChain message types to Groq roles
            role_mapping = {
                "human": "user",
                "ai": "assistant", 
                "system": "system",
                "assistant": "assistant"
            }
            role = role_mapping.get(msg.type, "user")  # default to "user"
            
            groq_messages.append({
                "role": role,
                "content": msg.content
            })
            
            # Log each message using LLM message logging
            log_llm_message(
                message_type=role,
                content=str(msg.content),
                scope=scope,
                model=self.model_name
            )
        
        # Prepare Groq API parameters
        # Check if stream is overridden in kwargs
        use_stream = kwargs.pop('stream', self.stream)
        
        # Get streaming handler: kwargs > instance > default
        streaming_handler = kwargs.pop('streaming_handler', None)
        if streaming_handler is None and use_stream:
            # Use instance handler if set, otherwise default to logging handler
            streaming_handler = self.streaming_handler
            if streaming_handler is None:
                streaming_handler = LoggingStreamingHandler(scope=scope)
        
        groq_kwargs = {
            "model": self.model_name,
            "messages": groq_messages,
            "temperature": self.temperature,
            "stream": use_stream,
        }
        
        # Add optional parameters
        if self.max_tokens:
            groq_kwargs["max_tokens"] = self.max_tokens
        
        if stop:
            groq_kwargs["stop"] = stop
            self.logger.info(f"Stop sequences: {stop}", scope=scope)
        
        # Filter out non-Groq parameters
        filtered_kwargs = {k: v for k, v in kwargs.items() 
                          if k not in ['callbacks', 'run_manager']}
        groq_kwargs.update(filtered_kwargs)
        
        if filtered_kwargs:
            self.logger.info(f"Additional parameters: {list(filtered_kwargs.keys())}", scope=scope)
        
        try:
            self.logger.info(f"Making Groq API call (stream={use_stream})", scope=scope)
            response = self.client.chat.completions.create(**groq_kwargs)
            
            # Handle streaming response
            if use_stream:
                # Notify handler that streaming is starting
                streaming_handler.on_llm_start(self.model_name, groq_messages)
                
                response_content = ""
                try:
                    for chunk in response:
                        # Check if chunk has choices and content
                        if chunk.choices and len(chunk.choices) > 0:
                            if chunk.choices[0].delta.content:
                                token = chunk.choices[0].delta.content
                                response_content += token
                                # Notify handler of new token
                                streaming_handler.on_llm_new_token(token)
                    
                    # Calculate timing
                    duration = time.time() - start_time
                    
                    # Notify handler that streaming is complete
                    streaming_handler.on_llm_end(
                        response_content, 
                        model=self.model_name,
                        duration=duration
                    )
                    
                    generation = Generation(text=response_content)
                    return LLMResult(generations=[[generation]])
                    
                except Exception as e:
                    streaming_handler.on_llm_error(e)
                    raise
            else:
                # Handle non-streaming response
                # Calculate timing
                duration = time.time() - start_time
                
                # Extract response content
                response_content = response.choices[0].message.content
                
                # Log response
                log_llm_message(
                    message_type="output",
                    content=response_content,
                    scope=scope,
                    model=self.model_name
                )
                
                # Log completion details
                self.logger.info(
                    f"Groq API call completed successfully in {duration:.2f}s",
                    scope=scope
                )
                
                generation = Generation(text=response_content)
                return LLMResult(generations=[[generation]])
            
        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(
                f"Groq API call failed after {duration:.2f}s: {str(e)}",
                scope=scope
            )
            raise RuntimeError(f"Groq API error: {e}")

    def invoke(self, input: Any, config: Optional[Dict] = None, **kwargs: Any) -> Any:
        """Main entry point for the LLM."""
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'groq_wrapper')
        
        self.logger.info(
            f"GroqWrapper.invoke called with input type: {type(input).__name__}",
            scope=scope
        )
        
        if isinstance(input, str):
            messages = [HumanMessage(content=input)]
        elif isinstance(input, list):
            messages = input
        else:
            messages = [HumanMessage(content=str(input))]
        
        # Pass scope to _generate
        result = self._generate(messages, _scope=scope, **kwargs)
        response_text = result.generations[0][0].text
        
        self.logger.info(
            f"GroqWrapper.invoke completed, response length: {len(response_text)} characters",
            scope=scope
        )
        
        return response_text

    def predict(self, text: str, **kwargs: Any) -> str:
        """Predict text from a string input."""
        return self.invoke(text, **kwargs)

    def predict_messages(self, messages: List[BaseMessage], **kwargs: Any) -> BaseMessage:
        """Predict message from a list of messages."""
        result = self._generate(messages, **kwargs)
        return AIMessage(content=result.generations[0][0].text)

    def generate_prompt(self, prompts: List[Any], stop: Optional[List[str]] = None, **kwargs: Any) -> LLMResult:
        """Generate from a list of prompts."""
        messages = []
        for prompt in prompts:
            if hasattr(prompt, 'to_messages'):
                messages.extend(prompt.to_messages())
            else:
                messages.append(HumanMessage(content=str(prompt)))
        return self._generate(messages, stop=stop, **kwargs)

    # Async methods (not implemented, but required)
    async def agenerate_prompt(self, prompts: List[Any], **kwargs: Any) -> LLMResult:
        raise NotImplementedError("Async not implemented")

    async def apredict(self, text: str, **kwargs: Any) -> str:
        raise NotImplementedError("Async not implemented")

    async def apredict_messages(self, messages: List[BaseMessage], **kwargs: Any) -> BaseMessage:
        raise NotImplementedError("Async not implemented")

    @property
    def _llm_type(self) -> str:
        return "groq"
