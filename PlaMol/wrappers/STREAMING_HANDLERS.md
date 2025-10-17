# Streaming Handlers for LLM Wrappers

## Overview

The LLM wrappers now support custom streaming handlers that process tokens as they arrive in real-time. This provides much more flexibility than just accumulating the response.

## Quick Start

```python
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler

# Create wrapper with streaming enabled
llm = GroqWrapper(stream=True)

# Create a handler
handler = ConsoleStreamingHandler(prefix="AI: ", suffix="\n")

# Use it
response = llm.invoke(
    "What is machine learning?",
    streaming_handler=handler
)
```

## Available Handlers

### 1. ConsoleStreamingHandler

Prints tokens to console in real-time (perfect for CLI applications).

```python
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler

handler = ConsoleStreamingHandler(
    prefix="🤖 ",      # Printed before streaming starts
    suffix="\n",       # Printed after streaming ends
    flush=True         # Flush output after each token
)

response = llm.invoke("Your question", streaming_handler=handler)
```

**Use cases:**
- CLI applications
- Real-time user feedback
- Demo/debugging

### 2. CallbackStreamingHandler

Calls custom callback functions for each event.

```python
from PlaMol.wrappers.streaming_handler import CallbackStreamingHandler

def on_token(token):
    print(f"Received: {token}")

def on_end(response):
    print(f"Complete! Length: {len(response)}")

handler = CallbackStreamingHandler(
    on_start=lambda model, msgs: print(f"Starting {model}"),
    on_token=on_token,
    on_end=on_end,
    on_error=lambda e: print(f"Error: {e}")
)

response = llm.invoke("Your question", streaming_handler=handler)
```

**Use cases:**
- Custom processing logic
- UI updates
- Analytics/monitoring
- Event-driven architectures

### 3. AccumulatorStreamingHandler

Silently accumulates tokens and provides the complete response.

```python
from PlaMol.wrappers.streaming_handler import AccumulatorStreamingHandler

handler = AccumulatorStreamingHandler()

response = llm.invoke("Your question", streaming_handler=handler)

# Access accumulated data
print(f"Tokens: {handler.tokens}")
print(f"Complete: {handler.complete_response}")
```

**Use cases:**
- When you need token-by-token data
- Testing
- Token analysis

### 4. LoggingStreamingHandler (Default)

Uses PlaMol's logging system to log streaming events.

```python
from PlaMol.wrappers.streaming_handler import LoggingStreamingHandler

handler = LoggingStreamingHandler(
    scope="my_agent",
    log_tokens=True,      # Log individual tokens
    log_interval=10       # Log every 10 tokens
)

response = llm.invoke("Your question", streaming_handler=handler)
```

**Use cases:**
- Production environments
- Debugging
- Audit trails
- **Default**: This is used automatically when `stream=True` and no handler is specified

### 5. CompositeStreamingHandler

Combines multiple handlers to run simultaneously.

```python
from PlaMol.wrappers.streaming_handler import CompositeStreamingHandler

# Combine multiple handlers
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(prefix="🔵 "),
    LoggingStreamingHandler(scope="my_scope"),
    AccumulatorStreamingHandler()
])

response = llm.invoke("Your question", streaming_handler=handler)
```

**Use cases:**
- Console output + logging
- Multiple simultaneous outputs
- Complex workflows

## Creating Custom Handlers

Create your own handler by extending `StreamingHandler`:

```python
from PlaMol.wrappers.streaming_handler import StreamingHandler

class MyCustomHandler(StreamingHandler):
    def on_llm_start(self, model: str, messages: List[dict]) -> None:
        """Called when streaming starts."""
        print(f"Starting with {model}")
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Called for each new token."""
        print(f"Token: {token}")
    
    def on_llm_end(self, response: str, **kwargs) -> None:
        """Called when streaming ends."""
        print(f"Complete: {response}")
    
    def on_llm_error(self, error: Exception, **kwargs) -> None:
        """Called if an error occurs."""
        print(f"Error: {error}")

# Use it
handler = MyCustomHandler()
response = llm.invoke("Your question", streaming_handler=handler)
```

## Usage Patterns

### Pattern 1: Initialize with streaming, specify handler per call

```python
llm = GroqWrapper(stream=True)

# Different handlers for different calls
response1 = llm.invoke("Q1", streaming_handler=ConsoleStreamingHandler())
response2 = llm.invoke("Q2", streaming_handler=LoggingStreamingHandler())
```

### Pattern 2: Override streaming at runtime

```python
llm = GroqWrapper(stream=False)  # Default: no streaming

# But enable for this call with a handler
response = llm.invoke(
    "Question",
    stream=True,
    streaming_handler=ConsoleStreamingHandler()
)
```

### Pattern 3: Use default handler

```python
llm = GroqWrapper(stream=True)

# No handler specified = uses LoggingStreamingHandler by default
response = llm.invoke("Question")
```

### Pattern 4: Composite handlers for complex scenarios

```python
# Real-time console + logging + accumulation
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(prefix="AI: "),
    LoggingStreamingHandler(scope="production"),
    AccumulatorStreamingHandler()
])

response = llm.invoke("Question", streaming_handler=handler)
```

## Handler Lifecycle

Each handler goes through this lifecycle:

1. **on_llm_start** - Called once when streaming begins
   - Receives: model name, messages
   
2. **on_llm_new_token** - Called for each token
   - Receives: token string
   - Called many times during streaming
   
3. **on_llm_end** - Called once when streaming completes
   - Receives: complete response, model, duration
   
4. **on_llm_error** - Called if an error occurs
   - Receives: exception

## Performance Considerations

- **ConsoleStreamingHandler**: Minimal overhead, I/O bound
- **CallbackStreamingHandler**: Depends on callback complexity
- **AccumulatorStreamingHandler**: Very lightweight
- **LoggingStreamingHandler**: Minimal overhead (logs async)
- **CompositeStreamingHandler**: Sum of all child handlers

## Error Handling

All handlers have error handling built-in:

```python
handler = ConsoleStreamingHandler()

try:
    response = llm.invoke("Question", streaming_handler=handler)
except Exception as e:
    # Handler's on_llm_error was called
    # Exception is still raised for you to handle
    print(f"Request failed: {e}")
```

## Examples

### Example 1: Real-time Chat UI

```python
class ChatUIHandler(StreamingHandler):
    def __init__(self, ui_callback):
        self.ui_callback = ui_callback
        self.buffer = ""
    
    def on_llm_start(self, model, messages):
        self.buffer = ""
        self.ui_callback("clear")
    
    def on_llm_new_token(self, token, **kwargs):
        self.buffer += token
        self.ui_callback("update", self.buffer)
    
    def on_llm_end(self, response, **kwargs):
        self.ui_callback("complete", response)
    
    def on_llm_error(self, error, **kwargs):
        self.ui_callback("error", str(error))

# Use with your UI
handler = ChatUIHandler(ui_callback=my_ui_update_function)
response = llm.invoke("Question", streaming_handler=handler)
```

### Example 2: Token Counter

```python
class TokenCounterHandler(StreamingHandler):
    def __init__(self):
        self.count = 0
        self.start_time = None
    
    def on_llm_start(self, model, messages):
        self.count = 0
        self.start_time = time.time()
    
    def on_llm_new_token(self, token, **kwargs):
        self.count += 1
    
    def on_llm_end(self, response, **kwargs):
        duration = time.time() - self.start_time
        print(f"Tokens: {self.count}")
        print(f"Tokens/sec: {self.count/duration:.2f}")
    
    def on_llm_error(self, error, **kwargs):
        pass

handler = TokenCounterHandler()
response = llm.invoke("Question", streaming_handler=handler)
print(f"Total tokens: {handler.count}")
```

### Example 3: File Writer

```python
class FileStreamingHandler(StreamingHandler):
    def __init__(self, filepath):
        self.filepath = filepath
        self.file = None
    
    def on_llm_start(self, model, messages):
        self.file = open(self.filepath, 'w')
    
    def on_llm_new_token(self, token, **kwargs):
        self.file.write(token)
        self.file.flush()
    
    def on_llm_end(self, response, **kwargs):
        self.file.close()
    
    def on_llm_error(self, error, **kwargs):
        if self.file:
            self.file.close()

handler = FileStreamingHandler("output.txt")
response = llm.invoke("Question", streaming_handler=handler)
```

## Testing

Run the test suite:

```bash
cd PlaMol/wrappers
python test_streaming_handlers.py
```

This will demonstrate all handler types with various scenarios.

## Notes

- **Default behavior**: When `stream=True` but no handler is specified, `LoggingStreamingHandler` is used
- **Non-streaming**: When `stream=False`, handlers are not used
- **Thread safety**: Handlers are called sequentially, no multi-threading issues
- **Error recovery**: If a handler raises an exception, it's logged but doesn't stop other handlers (in CompositeStreamingHandler)

