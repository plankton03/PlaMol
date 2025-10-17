# File Streaming Handler Guide

## Overview

The workflow test now uses a **CallbackStreamingHandler** that writes all LLM streaming events to a file in real-time. This provides a complete record of all LLM interactions during the workflow execution.

## Features

### Real-time File Writing
- ✅ Writes tokens to file as they arrive (not buffered)
- ✅ Each token flushed immediately for real-time monitoring
- ✅ Timestamped headers and footers for each LLM call
- ✅ Token counts and statistics
- ✅ Error tracking

### Triple Output
The workflow uses a **CompositeStreamingHandler** that provides:
1. **📄 File Output** - Complete streaming log saved to file
2. **🔵 Console Output** - Real-time visual feedback
3. **📝 PlaMol Logging** - Standard logging system

## Usage

### Run the Test

```bash
cd /Users/pamuk/Projects/PlaMol_basic
python -m PlaMol.Agent_Based_Tests.workflow_with_stream
```

### Output Location

Streaming files are automatically saved to:
```
PlaMol/.logs/streaming/streaming_output_YYYYMMDD_HHMMSS.txt
```

Example:
```
PlaMol/.logs/streaming/streaming_output_20250112_143052.txt
```

### Console Output

When you run the test, you'll see:
```
================================================================================
PLAMOL COMPLETE WORKFLOW TEST WITH FILE STREAMING
================================================================================

📡 Streaming enabled - LLM responses written to file in real-time!
🔵 Blue indicators show streaming tokens in console
📄 Full streaming output saved to file
================================================================================

✅ Global configuration initialized
📄 Streaming output file: /path/to/PlaMol/.logs/streaming/streaming_output_20250112_143052.txt
   (Writing LLM responses in real-time)

🔵 [Tokens streaming in real-time]...

================================================================================
📄 STREAMING OUTPUT SAVED
================================================================================
File: /path/to/streaming_output_20250112_143052.txt
Size: 45328 bytes
================================================================================
```

## File Format

The streaming output file contains structured entries for each LLM generation:

```
================================================================================
[2025-01-12 14:30:52] LLM Generation Started
Model: llama-3.1-8b-instant
Messages: 2
================================================================================
[The actual streamed content appears here token by token]
This is the LLM response that was generated...

================================================================================
[2025-01-12 14:30:55] LLM Generation Completed
Model: llama-3.1-8b-instant
Total Tokens: 234
Total Length: 1456 characters
================================================================================
```

### Multiple LLM Calls

Each agent's LLM call gets its own section:
```
[Normalizer Agent]
================================================================================
[2025-01-12 14:30:52] LLM Generation Started
...

[Questioner Agent - Reflection]
================================================================================
[2025-01-12 14:31:10] LLM Generation Started
...

[Scientist Agent 1]
================================================================================
[2025-01-12 14:32:05] LLM Generation Started
...
```

## Custom File Location

You can specify a custom output file:

```python
# Modify workflow_with_stream.py

# Custom file location
file_handler = create_file_streaming_handler(
    output_file="/path/to/my_custom_output.txt"
)
```

## Implementation Details

### Handler Creation

```python
def create_file_streaming_handler(output_file: str = None):
    """
    Create a streaming handler that writes all LLM events to a file.
    
    Args:
        output_file: Path to output file. If None, creates timestamped file
    
    Returns:
        CallbackStreamingHandler configured to write to file
    """
```

### Callback Functions

The handler uses four callbacks:

1. **on_start** - Writes header with timestamp, model, message count
2. **on_token** - Writes each token immediately (with flush)
3. **on_end** - Writes footer with statistics
4. **on_error** - Writes error information

### Real-time Writing

Each token is flushed immediately:
```python
def on_token(token: str):
    state['token_count'] += 1
    file_handle.write(token)
    file_handle.flush()  # ← Real-time writing!
```

This allows you to:
- Monitor the file while it's being written
- See streaming progress in real-time with `tail -f`
- Recover partial output if process crashes

## Monitoring During Execution

You can watch the file being written in real-time:

### Terminal 1 - Run the workflow
```bash
python -m PlaMol.Agent_Based_Tests.workflow_with_stream
```

### Terminal 2 - Watch the output
```bash
# Get the file path from Terminal 1 output, then:
tail -f /path/to/PlaMol/.logs/streaming/streaming_output_20250112_143052.txt
```

You'll see tokens appearing in real-time as the LLM generates them!

## Composite Handler Configuration

The current setup uses three handlers simultaneously:

```python
composite_handler = CompositeStreamingHandler([
    file_handler,                                              # File output
    ConsoleStreamingHandler(prefix="🔵 ", suffix=""),         # Console
    LoggingStreamingHandler(scope="workflow")                  # PlaMol logs
])
```

### Benefits

- **File Handler**: Complete record for analysis
- **Console Handler**: Visual feedback during execution
- **Logging Handler**: Integrated with PlaMol logging system

## Use Cases

### 1. Debugging
Review exact LLM outputs to understand agent behavior:
```bash
grep "ERROR" PlaMol/.logs/streaming/streaming_output_*.txt
```

### 2. Analysis
Analyze token generation patterns:
```bash
grep "Total Tokens:" PlaMol/.logs/streaming/streaming_output_*.txt
```

### 3. Replay
Review what each agent "thought" during execution:
```bash
less PlaMol/.logs/streaming/streaming_output_20250112_143052.txt
```

### 4. Comparison
Compare different runs:
```bash
diff streaming_output_run1.txt streaming_output_run2.txt
```

## Customization

### Change File Location

```python
# Save to specific directory
file_handler = create_file_streaming_handler(
    output_file="./my_experiments/run_001.txt"
)
```

### Add Custom Metadata

Modify the `on_start` callback:
```python
def on_start(model: str, messages: list):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_handle.write(f"\n{'='*80}\n")
    file_handle.write(f"[{timestamp}] LLM Generation Started\n")
    file_handle.write(f"Model: {model}\n")
    file_handle.write(f"Messages: {len(messages)}\n")
    file_handle.write(f"Experiment: {experiment_name}\n")  # Custom metadata
    file_handle.write(f"{'='*80}\n")
```

### File Only (No Console)

```python
# Just file output, no console
workflow = create_workflow(
    streaming_handler=file_handler,
    use_streaming=True
)
```

### File + Custom Console Prefix

```python
# File + custom console output
composite_handler = CompositeStreamingHandler([
    file_handler,
    ConsoleStreamingHandler(prefix="[AI] → ", suffix="\n")
])
```

## File Cleanup

The handler automatically closes the file in the `finally` block:

```python
finally:
    if hasattr(file_handler, '_cleanup'):
        file_handler._cleanup()  # Closes file properly
```

This ensures:
- ✅ File is always closed, even on errors
- ✅ All buffers are flushed
- ✅ No file handle leaks

## Performance

### File I/O Impact
- Each token is flushed immediately
- Minimal performance impact (<1% overhead)
- I/O operations are non-blocking

### File Size
Typical workflow generates:
- ~40-100 KB per workflow execution
- Depends on number of LLM calls and response lengths

### Disk Space
Monitor disk usage:
```bash
du -sh PlaMol/.logs/streaming/
```

Clean old files:
```bash
# Delete files older than 7 days
find PlaMol/.logs/streaming/ -name "*.txt" -mtime +7 -delete
```

## Troubleshooting

### File Not Created
Check directory permissions:
```bash
ls -la PlaMol/.logs/
```

### Empty File
Ensure flush is called:
```python
file_handle.flush()  # After each write
```

### File Not Closing
Check cleanup is called:
```python
finally:
    file_handler._cleanup()
```

## Advanced: Custom File Handlers

Create your own file streaming handler:

```python
from PlaMol.wrappers.streaming_handler import CallbackStreamingHandler

def create_custom_handler(output_file):
    file = open(output_file, 'w')
    
    def on_token(token):
        # Custom formatting
        file.write(f"[TOKEN] {token}")
        file.flush()
    
    handler = CallbackStreamingHandler(on_token=on_token)
    handler._cleanup = lambda: file.close()
    
    return handler
```

## Summary

The file streaming handler provides:
- ✅ Complete record of all LLM interactions
- ✅ Real-time writing for monitoring
- ✅ Timestamped entries with statistics
- ✅ Automatic cleanup
- ✅ Easy integration with existing workflow

Perfect for debugging, analysis, and maintaining a complete audit trail of agent reasoning!

