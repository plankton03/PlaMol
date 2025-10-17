# Streaming IndexError Fix

## Problem

When running the workflow with streaming enabled, an `IndexError` occurred:

```
IndexError: list index out of range
```

**Location:** `metis_wrapper.py` line 218 (and similar in `groq_wrapper.py`)

```python
if chunk.choices[0].delta.content:  # ❌ Error here
   ~~~~~~~~~~~~~^^^
```

## Root Cause

When streaming responses from LLM APIs (both OpenAI via Metis and Groq), not all chunks contain `choices`. Some chunks are:
- **Metadata chunks** - Containing information about the stream
- **Initialization chunks** - Setting up the streaming connection
- **End-of-stream markers** - Signaling completion
- **Empty chunks** - Protocol-level messages

The code assumed every chunk would have at least one choice, leading to an `IndexError` when accessing `chunk.choices[0]` on an empty list.

## Fix

Added a safety check before accessing `chunk.choices[0]`:

### Before (Broken)
```python
for chunk in response:
    if chunk.choices[0].delta.content:  # ❌ Crashes on empty chunks
        token = chunk.choices[0].delta.content
        response_content += token
        streaming_handler.on_llm_new_token(token)
```

### After (Fixed)
```python
for chunk in response:
    # Check if chunk has choices and content
    if chunk.choices and len(chunk.choices) > 0:  # ✅ Safe check
        if chunk.choices[0].delta.content:
            token = chunk.choices[0].delta.content
            response_content += token
            streaming_handler.on_llm_new_token(token)
```

## Files Modified

1. **`PlaMol/wrappers/metis_wrapper.py`**
   - Line ~218: Added safety check in `_generate_openai()` method

2. **`PlaMol/wrappers/groq_wrapper.py`**
   - Line ~191: Added safety check in `_generate()` method

## Why This Works

The fix adds two conditions:
1. `chunk.choices` - Checks if the `choices` attribute exists and is not None
2. `len(chunk.choices) > 0` - Checks if the choices list has at least one element

Only when both conditions are met do we attempt to access `chunk.choices[0]`, preventing the `IndexError`.

## Testing

After this fix, the workflow should run without errors:

```bash
python -m PlaMol.Agent_Based_Tests.workflow_with_stream
```

Expected behavior:
- ✅ No `IndexError`
- ✅ Streaming works correctly
- ✅ Empty chunks are silently skipped
- ✅ Only chunks with content are processed

## Additional Notes

### Why Do Empty Chunks Exist?

Different streaming protocols have different chunk types:

**Server-Sent Events (SSE):**
- `data:` lines with content
- `event:` lines with event types
- Empty lines as separators
- `: comment` lines

**OpenAI Streaming:**
- `role` chunks (setting up assistant role)
- `content` chunks (actual tokens)
- `finish_reason` chunks (completion signal)
- Metadata chunks

### Defensive Programming

This fix follows defensive programming principles:
- **Never assume** data structure contents
- **Always validate** before accessing nested attributes
- **Fail gracefully** when data is unexpected

### Similar Pattern

If you see similar streaming loops elsewhere, apply the same pattern:

```python
for chunk in stream:
    if hasattr(chunk, 'choices') and chunk.choices:
        if len(chunk.choices) > 0 and chunk.choices[0].delta.content:
            # Process content
            pass
```

## Prevention

To prevent similar issues in the future:

1. **Always check list length** before indexing
2. **Use defensive checks** with streaming APIs
3. **Test with different models** (behavior can vary)
4. **Log unexpected chunks** during development

Example defensive pattern:
```python
if chunk.choices and len(chunk.choices) > 0:
    choice = chunk.choices[0]
    if hasattr(choice, 'delta') and choice.delta:
        if hasattr(choice.delta, 'content') and choice.delta.content:
            # Safe to use choice.delta.content
            pass
```

## Status

✅ **FIXED** - Both wrappers now handle empty chunks gracefully.

