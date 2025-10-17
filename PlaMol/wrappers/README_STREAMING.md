# Streaming Support for LLM Wrappers

## Overview

Both `GroqWrapper` and `MetisWrapper` now support streaming with **custom handlers** that process tokens as they arrive in real-time.

## Quick Start

### Basic Streaming with Console Output

```python
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler

# Create wrapper with streaming and default handler
handler = ConsoleStreamingHandler(prefix="AI: ", suffix="\n")
llm = GroqWrapper(stream=True, streaming_handler=handler)

# Now all invocations use this handler automatically
response = llm.invoke("What is machine learning?")
# Output: AI: [tokens appear in real-time]...

response2 = llm.invoke("What is AI?")
# Output: AI: [tokens appear in real-time]...
```

### Default Streaming (Logging)

```python
llm = GroqWrapper(stream=True)

# No handler specified = uses LoggingStreamingHandler by default
response = llm.invoke("Your question")
# Tokens are logged via PlaMol logging system
```

## Built-in Handlers

### 1. **ConsoleStreamingHandler** 
Prints tokens to console in real-time
```python
handler = ConsoleStreamingHandler(prefix="🤖 ", suffix="\n")
```

### 2. **CallbackStreamingHandler**
Calls custom functions for each event
```python
handler = CallbackStreamingHandler(
    on_token=lambda token: print(token, end=''),
    on_end=lambda resp: print(f"\nDone: {len(resp)} chars")
)
```

### 3. **AccumulatorStreamingHandler**
Silently accumulates tokens for later access
```python
handler = AccumulatorStreamingHandler()
response = llm.invoke("Question", streaming_handler=handler)
print(handler.tokens)  # List of individual tokens
```

### 4. **LoggingStreamingHandler** (Default)
Uses PlaMol logging system
```python
handler = LoggingStreamingHandler(scope="my_agent", log_tokens=True)
```

### 5. **CompositeStreamingHandler**
Combines multiple handlers
```python
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(),
    LoggingStreamingHandler()
])
```

## Custom Handlers

Create your own by extending `StreamingHandler`:

```python
from PlaMol.wrappers.streaming_handler import StreamingHandler

class MyHandler(StreamingHandler):
    def on_llm_start(self, model, messages):
        print(f"Starting {model}")
    
    def on_llm_new_token(self, token, **kwargs):
        print(token, end='', flush=True)
    
    def on_llm_end(self, response, **kwargs):
        print(f"\nComplete!")
    
    def on_llm_error(self, error, **kwargs):
        print(f"Error: {error}")
```

## Configuration Options

### Option 1: Set handler at initialization (Recommended)

```python
# Set a default handler for all invocations
handler = ConsoleStreamingHandler(prefix="AI: ")
llm = GroqWrapper(stream=True, streaming_handler=handler)

# All calls use this handler
response1 = llm.invoke("Question 1")
response2 = llm.invoke("Question 2")

# Override for a specific call
response3 = llm.invoke("Question 3", streaming_handler=LoggingStreamingHandler())
```

### Option 2: Set handler per call

```python
llm = GroqWrapper(stream=True)

# Specify handler for each call
llm.invoke("Q1", streaming_handler=ConsoleStreamingHandler())
llm.invoke("Q2", streaming_handler=LoggingStreamingHandler())
```

### Option 3: Enable streaming per call

```python
llm = GroqWrapper(stream=False)  # Default: no streaming

# Enable for specific call with handler
llm.invoke("Question", stream=True, streaming_handler=handler)
```

### Option 4: Use default handler (LoggingStreamingHandler)

```python
llm = GroqWrapper(stream=True)

# No handler specified = uses LoggingStreamingHandler automatically
response = llm.invoke("Question")
```

### Handler Priority

The handler selection follows this priority (highest to lowest):
1. **Per-call handler**: `streaming_handler` in `invoke()` kwargs
2. **Instance handler**: Set in wrapper `__init__()`
3. **Default handler**: `LoggingStreamingHandler` (automatic)

## Common Use Cases

### Real-time CLI Output
```python
handler = ConsoleStreamingHandler(prefix="Assistant: ")
response = llm.invoke("Explain AI", streaming_handler=handler)
```

### UI Updates
```python
def update_ui(token):
    ui.append_text(token)

handler = CallbackStreamingHandler(on_token=update_ui)
response = llm.invoke("Question", streaming_handler=handler)
```

### Multiple Outputs (Console + Logs)
```python
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(),
    LoggingStreamingHandler(scope="production")
])
response = llm.invoke("Question", streaming_handler=handler)
```

### Token Analysis
```python
handler = AccumulatorStreamingHandler()
response = llm.invoke("Question", streaming_handler=handler)

# Analyze tokens
print(f"Token count: {len(handler.tokens)}")
print(f"Avg token length: {sum(len(t) for t in handler.tokens) / len(handler.tokens)}")
```

## Features

✅ **Flexible**: Multiple built-in handlers + custom handlers  
✅ **Real-time**: Process tokens as they arrive  
✅ **Composable**: Combine multiple handlers  
✅ **Default**: Automatic logging when no handler specified  
✅ **Backward Compatible**: Works with existing code  
✅ **Both Wrappers**: Groq and Metis both supported  

## Documentation

- **`STREAMING_HANDLERS.md`** - Complete handler documentation
- **`streaming_handler.py`** - Handler implementations
- **`test_streaming_handlers.py`** - Example usage and tests

## Testing

```bash
cd PlaMol/wrappers
python test_streaming_handlers.py
```

## How It Works

1. **Enable streaming**: Set `stream=True` (wrapper or call level)
2. **Choose handler**: Pick a handler or use default
3. **Handlers receive events**:
   - `on_llm_start` - When generation begins
   - `on_llm_new_token` - For each token (real-time)
   - `on_llm_end` - When generation completes
   - `on_llm_error` - If an error occurs

## Performance

- **Minimal overhead**: Handlers are called synchronously
- **No buffering**: Tokens processed immediately
- **Efficient**: Default handler uses async logging

## Migration from Previous Version

**Old approach** (accumulated and logged at end):
```python
llm = GroqWrapper(stream=True)
response = llm.invoke("Question")
```

**New approach** (same result, uses LoggingStreamingHandler):
```python
llm = GroqWrapper(stream=True)
response = llm.invoke("Question")
# Behavior identical - uses default LoggingStreamingHandler
```

**For custom behavior** (new capability):
```python
llm = GroqWrapper(stream=True)
handler = ConsoleStreamingHandler()  # or any other handler
response = llm.invoke("Question", streaming_handler=handler)
```

## Notes

- When `stream=False`, no handlers are used
- Default handler: `LoggingStreamingHandler` (when `stream=True` and no handler specified)
- Handlers are optional - if not specified, sensible defaults are used
- All handlers support error handling
- CompositeStreamingHandler catches handler errors to prevent one handler from breaking others

---

For detailed handler documentation, see [`STREAMING_HANDLERS.md`](STREAMING_HANDLERS.md)
