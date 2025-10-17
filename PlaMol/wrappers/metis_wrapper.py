"""
Metis LLM Wrapper

This module provides a LangChain-compatible wrapper for Metis LLM API.
It is model-aware and can handle different model types:
- OpenAI models: Uses OpenAI client
- Other models: Uses appropriate Metis APIs
"""

import os
import time
import json
import requests
from typing import List, Optional, Any, Dict
from langchain_core.language_models.base import BaseLanguageModel
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.outputs import LLMResult, Generation
from pydantic import Field
from openai import OpenAI

# Import configuration system
from ..config import get_llm_config
from ..utils.logger import PlaMolLogger, get_logger, log_llm_message
from .streaming_handler import StreamingHandler, LoggingStreamingHandler


class MetisWrapper(BaseLanguageModel):
    """LangChain-compatible wrapper for Metis LLM API with model awareness."""
    
    model_name: str = Field(default="gpt-3.5-turbo-0125")
    temperature: float = Field(default=0.1)
    max_tokens: Optional[int] = Field(default=None)
    stream: bool = Field(default=False)
    streaming_handler: Optional[StreamingHandler] = Field(default=None, exclude=True)
    client: Any = Field(default=None, exclude=True)  # exclude from serialization
    base_url: str = Field(default="")
    api_key: str = Field(default="")
    logger: PlaMolLogger = Field(default=None)
    
    def __init__(
        self, 
        model_name: str = "gpt-3.5-turbo-0125", 
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        streaming_handler: Optional[StreamingHandler] = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.stream = stream
        self.streaming_handler = streaming_handler
        
        # Initialize logger
        self.logger = get_logger()
        
        # Log initialization
        handler_type = streaming_handler.__class__.__name__ if streaming_handler else "None"
        self.logger.info(
            f"Initializing MetisWrapper with model: {model_name}, temperature: {temperature}, "
            f"max_tokens: {max_tokens}, stream: {stream}, streaming_handler: {handler_type}",
            scope="metis_wrapper"
        )
        
        # Get Metis configuration from config system
        try:
            metis_config = get_llm_config("metis")
            self.api_key = metis_config.api_key
            self.base_url = metis_config.base_url
            
            # Use config values if not provided
            if self.max_tokens is None:
                self.max_tokens = metis_config.max_tokens
                
            self.logger.info(
                f"Configuration loaded successfully. Base URL: {self.base_url}",
                scope="metis_wrapper"
            )
                
        except Exception as e:
            self.logger.error(f"Failed to load Metis configuration: {e}", scope="metis_wrapper")
            raise ValueError(f"Failed to load Metis configuration: {e}")
        
        if not self.api_key:
            self.logger.error("Metis API key not found in configuration", scope="metis_wrapper")
            raise ValueError("Metis API key not found in configuration")
        if not self.base_url:
            self.logger.error("Metis base URL not found in configuration", scope="metis_wrapper")
            raise ValueError("Metis base URL not found in configuration")
        
        # Initialize appropriate client based on model type
        self._initialize_client()

    def _initialize_client(self):
        """Initialize the appropriate client based on model type."""
        if self._is_openai_model():
            # Use OpenAI client for OpenAI models
            try:
                self.client = OpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
                self.logger.info(
                    f"OpenAI client initialized for model: {self.model_name}",
                    scope="metis_wrapper"
                )
            except Exception as e:
                self.logger.error(f"Failed to initialize OpenAI client: {e}", scope="metis_wrapper")
                raise
        else:
            # For other models, we'll use direct API calls
            self.client = None
            self.logger.info(
                f"Using direct API calls for non-OpenAI model: {self.model_name}",
                scope="metis_wrapper"
            )

    def _is_openai_model(self) -> bool:
        """Check if the model is an OpenAI model."""
        openai_models = [
            "gpt-3.5-turbo", "gpt-3.5-turbo-0125", "gpt-3.5-turbo-16k",
            "gpt-4", "gpt-4-0125-preview", "gpt-4-turbo", "gpt-4-turbo-preview",
            "gpt-4o", "gpt-4o-mini", "gpt-5-mini"
        ]
        return any(model in self.model_name.lower() for model in openai_models)

    def _generate_openai(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate response using OpenAI client."""
        
        start_time = time.time()
        
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'metis_wrapper')
        
        # Log request details
        self.logger.info(
            f"Starting OpenAI API request via Metis with {len(messages)} messages, temperature: {self.temperature}, max_tokens: {self.max_tokens}",
            scope=scope
        )
        
        # Convert LangChain messages to OpenAI format
        openai_messages = []
        for msg in messages:
            role_mapping = {
                "human": "user",
                "ai": "assistant", 
                "system": "system",
                "assistant": "assistant"
            }
            role = role_mapping.get(msg.type, "user")
            
            openai_messages.append({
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
        
        # Prepare OpenAI API parameters
        # Check if stream is overridden in kwargs
        use_stream = kwargs.pop('stream', self.stream)
        
        # Get streaming handler: kwargs > instance > default
        streaming_handler = kwargs.pop('streaming_handler', None)
        if streaming_handler is None and use_stream:
            # Use instance handler if set, otherwise default to logging handler
            streaming_handler = self.streaming_handler
            if streaming_handler is None:
                streaming_handler = LoggingStreamingHandler(scope=scope)
        
        openai_kwargs = {
            "model": self.model_name,
            "messages": openai_messages,
            "stream": use_stream,
            # "temperature": self.temperature,
        }
        
        if self.max_tokens:
            openai_kwargs["max_tokens"] = self.max_tokens
        
        if stop:
            openai_kwargs["stop"] = stop
            self.logger.info(f"Stop sequences: {stop}", scope=scope)
        
        # Filter out non-OpenAI parameters
        filtered_kwargs = {k: v for k, v in kwargs.items() 
                          if k not in ['callbacks', 'run_manager']}
        openai_kwargs.update(filtered_kwargs)
        
        if filtered_kwargs:
            self.logger.info(f"Additional parameters: {list(filtered_kwargs.keys())}", scope=scope)
        
        try:
            self.logger.info(f"Making OpenAI API call via Metis (stream={use_stream})", scope=scope)
            response = self.client.chat.completions.create(**openai_kwargs)
            
            # Handle streaming response
            if use_stream:
                # Notify handler that streaming is starting
                streaming_handler.on_llm_start(self.model_name, openai_messages)
                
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
                    f"OpenAI API call via Metis completed successfully in {duration:.2f}s",
                    scope=scope
                )
                
                generation = Generation(text=response_content)
                return LLMResult(generations=[[generation]])
                
        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(
                f"OpenAI API call via Metis failed after {duration:.2f}s: {str(e)}",
                scope=scope
            )
            raise RuntimeError(f"OpenAI API error via Metis: {e}")

    def _generate_metis(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate response using Metis API for non-OpenAI models."""
        
        start_time = time.time()
        
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'metis_wrapper')
        
        # Log request details
        self.logger.info(
            f"Starting Metis API request with {len(messages)} messages, temperature: {self.temperature}, max_tokens: {self.max_tokens}",
            scope=scope
        )
        
        # Convert LangChain messages to Metis format
        metis_messages = []
        for msg in messages:
            role_mapping = {
                "human": "user",
                "ai": "assistant", 
                "system": "system",
                "assistant": "assistant"
            }
            role = role_mapping.get(msg.type, "user")
            
            metis_messages.append({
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
        
        # Prepare Metis API request
        # Check if stream is overridden in kwargs
        use_stream = kwargs.pop('stream', self.stream)
        
        # Get streaming handler: kwargs > instance > default
        streaming_handler = kwargs.pop('streaming_handler', None)
        if streaming_handler is None and use_stream:
            # Use instance handler if set, otherwise default to logging handler
            streaming_handler = self.streaming_handler
            if streaming_handler is None:
                streaming_handler = LoggingStreamingHandler(scope=scope)
        
        payload = {
            "model": self.model_name,
            "messages": metis_messages,
            "temperature": self.temperature,
            "stream": use_stream,
        }
        
        if self.max_tokens:
            payload["max_tokens"] = self.max_tokens
        
        if stop:
            payload["stop"] = stop
            self.logger.info(f"Stop sequences: {stop}", scope=scope)
        
        # Add any additional parameters
        filtered_kwargs = {k: v for k, v in kwargs.items() 
                          if k not in ['callbacks', 'run_manager']}
        payload.update(filtered_kwargs)
        
        if filtered_kwargs:
            self.logger.info(f"Additional parameters: {list(filtered_kwargs.keys())}", scope=scope)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            self.logger.info(f"Making Metis API call (stream={use_stream})", scope=scope)
            
            # Handle streaming response
            if use_stream:
                # Notify handler that streaming is starting
                streaming_handler.on_llm_start(self.model_name, metis_messages)
                
                response = requests.post(
                    f"{self.base_url}/v1/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=30,
                    stream=True
                )
                response.raise_for_status()
                
                response_content = ""
                try:
                    for line in response.iter_lines():
                        if line:
                            line_str = line.decode('utf-8')
                            if line_str.startswith('data: '):
                                data_str = line_str[6:]  # Remove 'data: ' prefix
                                if data_str.strip() == '[DONE]':
                                    break
                                try:
                                    data = json.loads(data_str)
                                    if 'choices' in data and len(data['choices']) > 0:
                                        delta = data['choices'][0].get('delta', {})
                                        content = delta.get('content', '')
                                        if content:
                                            response_content += content
                                            # Notify handler of new token
                                            streaming_handler.on_llm_new_token(content)
                                except json.JSONDecodeError:
                                    continue
                    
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
                response = requests.post(
                    f"{self.base_url}/v1/chat/completions",
                    json=payload,
                    headers=headers,
                    timeout=30
                )
                response.raise_for_status()
                
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                
                # Calculate timing
                duration = time.time() - start_time
                
                # Log response
                log_llm_message(
                    message_type="output",
                    content=content,
                    scope=scope,
                    model=self.model_name
                )
                
                # Log completion details
                self.logger.info(
                    f"Metis API call completed successfully in {duration:.2f}s",
                    scope=scope
                )
                
                generation = Generation(text=content)
                return LLMResult(generations=[[generation]])
            
        except requests.exceptions.RequestException as e:
            duration = time.time() - start_time
            self.logger.error(
                f"Metis API call failed after {duration:.2f}s: {str(e)}",
                scope=scope
            )
            raise RuntimeError(f"Metis API error: {e}")
        except KeyError as e:
            duration = time.time() - start_time
            self.logger.error(
                f"Unexpected response format from Metis API after {duration:.2f}s: {str(e)}",
                scope=scope
            )
            raise RuntimeError(f"Unexpected response format from Metis API: {e}")

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate response using appropriate method based on model type."""
        
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'metis_wrapper')
        
        is_openai = self._is_openai_model()
        self.logger.info(
            f"Using {'OpenAI client' if is_openai else 'Metis API'} for model: {self.model_name}",
            scope=scope
        )
        
        if is_openai:
            return self._generate_openai(messages, stop, _scope=scope, **kwargs)
        else:
            return self._generate_metis(messages, stop, _scope=scope, **kwargs)

    def invoke(self, input: Any, config: Optional[Dict] = None, **kwargs: Any) -> Any:
        """Main entry point for the LLM."""
        # Extract scope from kwargs or use default
        scope = kwargs.pop('_scope', 'metis_wrapper')
        
        self.logger.info(
            f"MetisWrapper.invoke called with input type: {type(input).__name__}",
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
            f"MetisWrapper.invoke completed, response length: {len(response_text)} characters",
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
        return "metis"
