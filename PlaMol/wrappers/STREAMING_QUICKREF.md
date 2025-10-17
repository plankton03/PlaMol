# Streaming Quick Reference

## Import
```python
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from PlaMol.wrappers.metis_wrapper import MetisWrapper
from PlaMol.wrappers.streaming_handler import (
    ConsoleStreamingHandler,
    CallbackStreamingHandler,
    AccumulatorStreamingHandler,
    LoggingStreamingHandler,
    CompositeStreamingHandler
)
```

## Quick Examples

### Console Output (Real-time) - Instance Handler
```python
# Set handler once at initialization
handler = ConsoleStreamingHandler(prefix="🤖 ")
llm = GroqWrapper(stream=True, streaming_handler=handler)

# Use for all invocations
response = llm.invoke("What is AI?")
response2 = llm.invoke("What is ML?")
```

### Console Output - Per-call Handler
```python
llm = GroqWrapper(stream=True)
handler = ConsoleStreamingHandler(prefix="🤖 ")
response = llm.invoke("What is AI?", streaming_handler=handler)
```

### Default (Logging Only)
```python
llm = GroqWrapper(stream=True)
response = llm.invoke("What is AI?")  # Auto-logs via LoggingStreamingHandler
```

### Custom Callback
```python
def my_callback(token):
    print(f"Got: {token}")

handler = CallbackStreamingHandler(on_token=my_callback)
response = llm.invoke("What is AI?", streaming_handler=handler)
```

### Multiple Handlers
```python
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(),
    LoggingStreamingHandler()
])
response = llm.invoke("What is AI?", streaming_handler=handler)
```

### Custom Handler
```python
from PlaMol.wrappers.streaming_handler import StreamingHandler

class MyHandler(StreamingHandler):
    def on_llm_start(self, model, messages):
        print("Starting...")
    
    def on_llm_new_token(self, token, **kwargs):
        print(token, end='')
    
    def on_llm_end(self, response, **kwargs):
        print("\nDone!")
    
    def on_llm_error(self, error, **kwargs):
        print(f"Error: {error}")

handler = MyHandler()
response = llm.invoke("What is AI?", streaming_handler=handler)
```

## Handler Comparison

| Handler | Use Case | Real-time Output | Accumulates | Logs |
|---------|----------|------------------|-------------|------|
| **ConsoleStreamingHandler** | CLI apps | ✅ | ❌ | ❌ |
| **CallbackStreamingHandler** | Custom logic | Via callback | ❌ | ❌ |
| **AccumulatorStreamingHandler** | Analysis | ❌ | ✅ | ❌ |
| **LoggingStreamingHandler** | Production | ❌ | ❌ | ✅ |
| **CompositeStreamingHandler** | Multiple outputs | Via children | Via children | Via children |

## Configuration

### Instance-level Handler (Recommended)
```python
# Set handler at initialization - applies to all invocations
handler = ConsoleStreamingHandler(prefix="AI: ")
llm = GroqWrapper(stream=True, streaming_handler=handler)

response1 = llm.invoke("Q1")  # Uses ConsoleStreamingHandler
response2 = llm.invoke("Q2")  # Uses ConsoleStreamingHandler

# Override for specific call
response3 = llm.invoke("Q3", streaming_handler=LoggingStreamingHandler())
```

### Call-level Handler
```python
llm = GroqWrapper(stream=True)  # No default handler

# Specify handler per call
llm.invoke("Q1", streaming_handler=ConsoleStreamingHandler())
llm.invoke("Q2", streaming_handler=LoggingStreamingHandler())
```

### Handler Priority

1. **Per-call** (highest): `invoke(..., streaming_handler=handler)`
2. **Instance**: `GroqWrapper(..., streaming_handler=handler)`
3. **Default** (lowest): `LoggingStreamingHandler` (automatic)

## Common Patterns

### Pattern: UI Updates
```python
def update_ui(token):
    ui_component.append_text(token)

handler = CallbackStreamingHandler(on_token=update_ui)
response = llm.invoke("Question", streaming_handler=handler)
```

### Pattern: Console + Logs
```python
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(prefix="AI: "),
    LoggingStreamingHandler(scope="chatbot")
])
response = llm.invoke("Question", streaming_handler=handler)
```

### Pattern: Token Analysis
```python
handler = AccumulatorStreamingHandler()
response = llm.invoke("Question", streaming_handler=handler)

print(f"Tokens: {len(handler.tokens)}")
print(f"First token: {handler.tokens[0]}")
```

### Pattern: Progress Indicator
```python
class ProgressHandler(StreamingHandler):
    def __init__(self):
        self.count = 0
    
    def on_llm_start(self, model, messages):
        print("Generating", end='')
    
    def on_llm_new_token(self, token, **kwargs):
        self.count += 1
        if self.count % 10 == 0:
            print(".", end='', flush=True)
    
    def on_llm_end(self, response, **kwargs):
        print(f" Done! ({self.count} tokens)")
    
    def on_llm_error(self, error, **kwargs):
        print(f" Error!")

handler = ProgressHandler()
response = llm.invoke("Question", streaming_handler=handler)
```

## Handler Lifecycle

```
1. on_llm_start(model, messages)     # Called once at start
2. on_llm_new_token(token)           # Called for each token (N times)
3. on_llm_end(response, ...)         # Called once at end
   OR
3. on_llm_error(error)               # Called if error occurs
```

## Testing

```bash
cd PlaMol/wrappers
python test_streaming_handlers.py
```

## Docs

- **README_STREAMING.md** - Quick start
- **STREAMING_HANDLERS.md** - Comprehensive guide
- **STREAMING_IMPLEMENTATION.md** - Technical details
- **STREAMING_QUICKREF.md** - This file

## Tips

💡 **Default is good**: When in doubt, use default (no handler specified)  
💡 **Console for demos**: Use `ConsoleStreamingHandler` for demos/debugging  
💡 **Callbacks for flexibility**: Use `CallbackStreamingHandler` for custom logic  
💡 **Composite for multiple**: Use `CompositeStreamingHandler` to combine handlers  
💡 **Custom for specific needs**: Extend `StreamingHandler` for specialized behavior  

## Troubleshooting

**Q: Not seeing real-time output?**  
A: Make sure `stream=True` and handler has real-time output (like `ConsoleStreamingHandler`)

**Q: Want to disable streaming temporarily?**  
A: Pass `stream=False` to specific invoke call

**Q: How to log AND output to console?**  
A: Use `CompositeStreamingHandler([ConsoleStreamingHandler(), LoggingStreamingHandler()])`

**Q: Handler not being called?**  
A: Ensure `stream=True` - handlers only work with streaming enabled

