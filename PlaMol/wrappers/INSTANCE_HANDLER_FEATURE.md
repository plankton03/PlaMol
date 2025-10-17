# Instance-Level Streaming Handler Feature

## Overview

Streaming handlers can now be set at the **wrapper initialization level**, making them apply to all invocations by default. This eliminates the need to pass the handler to every `invoke()` call.

## What Changed

### Before (Per-call handler)

```python
llm = GroqWrapper(stream=True)

# Had to pass handler every time
response1 = llm.invoke("Q1", streaming_handler=handler)
response2 = llm.invoke("Q2", streaming_handler=handler)
response3 = llm.invoke("Q3", streaming_handler=handler)
```

### After (Instance-level handler)

```python
# Set handler once at initialization
handler = ConsoleStreamingHandler(prefix="AI: ")
llm = GroqWrapper(stream=True, streaming_handler=handler)

# Handler applies to all invocations
response1 = llm.invoke("Q1")
response2 = llm.invoke("Q2")
response3 = llm.invoke("Q3")
```

## Usage

### Set Default Handler at Initialization

```python
from PlaMol.wrappers.groq_wrapper import GroqWrapper
from PlaMol.wrappers.streaming_handler import ConsoleStreamingHandler

# Create handler
handler = ConsoleStreamingHandler(prefix="🤖 ", suffix="\n")

# Pass it to wrapper initialization
llm = GroqWrapper(
    model_name="llama-3.1-8b-instant",
    stream=True,
    streaming_handler=handler  # Set default handler
)

# All invocations use this handler
response1 = llm.invoke("What is AI?")
response2 = llm.invoke("What is ML?")
response3 = llm.invoke("What is deep learning?")
```

### Override Instance Handler Per-Call

```python
# Instance has ConsoleStreamingHandler
llm = GroqWrapper(
    stream=True,
    streaming_handler=ConsoleStreamingHandler()
)

# Most calls use console handler
response1 = llm.invoke("Q1")  # Uses ConsoleStreamingHandler
response2 = llm.invoke("Q2")  # Uses ConsoleStreamingHandler

# Override for specific call
response3 = llm.invoke(
    "Q3",
    streaming_handler=LoggingStreamingHandler()  # Override to logging
)
```

## Handler Selection Priority

The system uses a three-level priority for handler selection:

1. **Per-call handler** (highest priority)
   ```python
   llm.invoke("Q", streaming_handler=handler)  # This one wins
   ```

2. **Instance handler** (medium priority)
   ```python
   llm = GroqWrapper(streaming_handler=handler)  # Used if no per-call handler
   ```

3. **Default handler** (lowest priority)
   ```python
   # LoggingStreamingHandler used if none specified
   ```

### Example of Priority

```python
# Set instance-level handler
instance_handler = ConsoleStreamingHandler()
llm = GroqWrapper(stream=True, streaming_handler=instance_handler)

# Uses instance handler
response1 = llm.invoke("Q1")  # Uses ConsoleStreamingHandler

# Per-call handler overrides instance handler
per_call_handler = LoggingStreamingHandler()
response2 = llm.invoke("Q2", streaming_handler=per_call_handler)  # Uses LoggingStreamingHandler

# Back to instance handler
response3 = llm.invoke("Q3")  # Uses ConsoleStreamingHandler again
```

## Implementation Details

### Modified Parameters

Both `GroqWrapper` and `MetisWrapper` now accept:

```python
def __init__(
    self,
    model_name: str = "...",
    temperature: float = 0.1,
    max_tokens: Optional[int] = None,
    stream: bool = False,
    streaming_handler: Optional[StreamingHandler] = None,  # NEW PARAMETER
    **kwargs
)
```

### Class Fields

```python
class GroqWrapper(BaseLanguageModel):
    # ... other fields ...
    streaming_handler: Optional[StreamingHandler] = Field(default=None, exclude=True)
```

### Handler Resolution Logic

```python
# Get streaming handler: kwargs > instance > default
streaming_handler = kwargs.pop('streaming_handler', None)
if streaming_handler is None and use_stream:
    # Use instance handler if set, otherwise default to logging handler
    streaming_handler = self.streaming_handler
    if streaming_handler is None:
        streaming_handler = LoggingStreamingHandler(scope=scope)
```

## Use Cases

### 1. Consistent CLI Output

```python
# Set up once
cli_handler = ConsoleStreamingHandler(prefix="Assistant: ", suffix="\n\n")
llm = GroqWrapper(stream=True, streaming_handler=cli_handler)

# Use throughout application
while True:
    user_input = input("You: ")
    response = llm.invoke(user_input)  # Always streams to console
```

### 2. Production Logging

```python
# All responses logged consistently
production_handler = LoggingStreamingHandler(
    scope="production_chatbot",
    log_tokens=True
)
llm = GroqWrapper(stream=True, streaming_handler=production_handler)

# All invocations logged
response = llm.invoke(user_query)
```

### 3. UI Integration

```python
def update_ui(token):
    chat_window.append_text(token)

ui_handler = CallbackStreamingHandler(on_token=update_ui)
llm = GroqWrapper(stream=True, streaming_handler=ui_handler)

# All responses update UI in real-time
response = llm.invoke(user_message)
```

### 4. Multi-output Setup

```python
# Console + logging for all invocations
handler = CompositeStreamingHandler([
    ConsoleStreamingHandler(),
    LoggingStreamingHandler(scope="agent")
])

llm = GroqWrapper(stream=True, streaming_handler=handler)

# All responses go to both console and logs
response = llm.invoke(query)
```

## Benefits

✅ **Less Repetition**: Set handler once, use everywhere  
✅ **Cleaner Code**: No need to pass handler to every invoke  
✅ **Consistency**: Ensures all invocations use same handler  
✅ **Flexibility**: Can still override per-call when needed  
✅ **Backward Compatible**: Old code works unchanged  

## Comparison

### Scenario: 10 API calls with console output

**Before:**
```python
llm = GroqWrapper(stream=True)
handler = ConsoleStreamingHandler()

for i in range(10):
    response = llm.invoke(f"Question {i}", streaming_handler=handler)
    # 20 lines total (2 per iteration)
```

**After:**
```python
handler = ConsoleStreamingHandler()
llm = GroqWrapper(stream=True, streaming_handler=handler)

for i in range(10):
    response = llm.invoke(f"Question {i}")
    # 12 lines total - much cleaner!
```

## Migration Guide

### Step 1: Identify Repeated Handler Usage

Look for code where the same handler is passed multiple times:

```python
# Old pattern
handler = ConsoleStreamingHandler()
response1 = llm.invoke("Q1", streaming_handler=handler)
response2 = llm.invoke("Q2", streaming_handler=handler)
response3 = llm.invoke("Q3", streaming_handler=handler)
```

### Step 2: Move Handler to Initialization

```python
# New pattern
handler = ConsoleStreamingHandler()
llm = GroqWrapper(stream=True, streaming_handler=handler)

response1 = llm.invoke("Q1")
response2 = llm.invoke("Q2")
response3 = llm.invoke("Q3")
```

### Step 3: Keep Per-call Handlers for Exceptions

```python
# Most use instance handler, special case uses different handler
response1 = llm.invoke("Q1")  # Instance handler
response2 = llm.invoke("Q2")  # Instance handler
response3 = llm.invoke("Q3", streaming_handler=special_handler)  # Override
```

## Testing

A new test demonstrates this feature:

```bash
cd PlaMol/wrappers
python test_streaming_handlers.py
# Look for "Test 2: Instance-level Handler"
```

## Documentation

Updated documentation:
- `README_STREAMING.md` - Shows instance-level configuration
- `STREAMING_QUICKREF.md` - Quick reference with examples
- `test_streaming_handlers.py` - New test: `test_instance_handler()`

## Notes

- Instance handler is stored in `self.streaming_handler`
- Per-call handlers always take priority
- If no instance handler set, defaults to `LoggingStreamingHandler`
- Works identically for both `GroqWrapper` and `MetisWrapper`
- Handler is excluded from serialization (`exclude=True` in Field)

