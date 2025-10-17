"""
Test script for streaming handlers in LLM wrappers.

This script demonstrates how to use different streaming handlers
with GroqWrapper and MetisWrapper.
"""

from groq_wrapper import GroqWrapper
from metis_wrapper import MetisWrapper
from streaming_handler import (
    ConsoleStreamingHandler,
    CallbackStreamingHandler,
    AccumulatorStreamingHandler,
    LoggingStreamingHandler,
    CompositeStreamingHandler
)
from langchain_core.messages import HumanMessage, SystemMessage


def test_console_handler():
    """Test with ConsoleStreamingHandler - prints tokens in real-time."""
    print("\n" + "="*60)
    print("Test 1: Console Streaming Handler (Per-call)")
    print("="*60)
    print("This will print tokens to console as they arrive.\n")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # Create console handler
        handler = ConsoleStreamingHandler(
            prefix="🤖 AI: ",
            suffix="\n",
            flush=True
        )
        
        # Call with handler
        response = llm.invoke(
            "Count from 1 to 5.",
            streaming_handler=handler
        )
        
        print(f"\n✓ Complete response received: {len(response)} characters")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_instance_handler():
    """Test with handler set at instance level."""
    print("\n" + "="*60)
    print("Test 2: Instance-level Handler")
    print("="*60)
    print("This sets a handler at initialization - applies to all invocations.\n")
    
    try:
        # Set handler at initialization
        handler = ConsoleStreamingHandler(
            prefix="🟢 ",
            suffix="\n",
            flush=True
        )
        
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True,
            streaming_handler=handler  # Set default handler
        )
        
        # First invocation - uses instance handler
        print("First call (uses instance handler):")
        response1 = llm.invoke("What is 2+2?")
        
        # Second invocation - also uses instance handler
        print("\nSecond call (also uses instance handler):")
        response2 = llm.invoke("What is 3+3?")
        
        print(f"\n✓ Both calls completed successfully")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_callback_handler():
    """Test with CallbackStreamingHandler - custom callbacks."""
    print("\n" + "="*60)
    print("Test 3: Callback Streaming Handler")
    print("="*60)
    print("This uses custom callbacks for each event.\n")
    
    token_count = [0]  # Use list to modify in nested function
    
    def on_start(model, messages):
        print(f"🚀 Starting generation with {model}")
        print(f"   Number of messages: {len(messages)}")
    
    def on_token(token):
        token_count[0] += 1
        if token_count[0] % 5 == 0:
            print(f".", end='', flush=True)
    
    def on_end(response):
        print(f"\n✅ Generation complete!")
        print(f"   Total tokens: {token_count[0]}")
        print(f"   Response length: {len(response)} characters")
        print(f"   First 100 chars: {response[:100]}...")
    
    def on_error(error):
        print(f"\n❌ Error occurred: {error}")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # Create callback handler
        handler = CallbackStreamingHandler(
            on_start=on_start,
            on_token=on_token,
            on_end=on_end,
            on_error=on_error
        )
        
        # Call with handler
        response = llm.invoke(
            "What is artificial intelligence? Give a brief explanation.",
            streaming_handler=handler
        )
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_accumulator_handler():
    """Test with AccumulatorStreamingHandler - accumulates tokens."""
    print("\n" + "="*60)
    print("Test 4: Accumulator Streaming Handler")
    print("="*60)
    print("This accumulates tokens silently and provides the complete response.\n")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # Create accumulator handler
        handler = AccumulatorStreamingHandler()
        
        # Call with handler
        print("Generating response (silent mode)...")
        response = llm.invoke(
            "What is 7 * 8?",
            streaming_handler=handler
        )
        
        print(f"✓ Complete response: {response}")
        print(f"✓ Token count: {len(handler.tokens)}")
        print(f"✓ First few tokens: {handler.tokens[:5]}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_logging_handler():
    """Test with LoggingStreamingHandler - uses PlaMol logging."""
    print("\n" + "="*60)
    print("Test 5: Logging Streaming Handler")
    print("="*60)
    print("This logs streaming events using PlaMol logging system.\n")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # Create logging handler
        handler = LoggingStreamingHandler(
            scope="test_streaming",
            log_tokens=True,
            log_interval=10
        )
        
        print("Generating response (check logs for details)...")
        response = llm.invoke(
            "Explain quantum computing briefly.",
            streaming_handler=handler
        )
        
        print(f"✓ Response received: {len(response)} characters")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_composite_handler():
    """Test with CompositeStreamingHandler - multiple handlers at once."""
    print("\n" + "="*60)
    print("Test 6: Composite Streaming Handler")
    print("="*60)
    print("This combines multiple handlers (console + accumulator + logging).\n")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # Create multiple handlers
        console_handler = ConsoleStreamingHandler(prefix="🔵 ", suffix="\n")
        accumulator_handler = AccumulatorStreamingHandler()
        logging_handler = LoggingStreamingHandler(scope="composite_test")
        
        # Combine them
        handler = CompositeStreamingHandler([
            console_handler,
            accumulator_handler,
            logging_handler
        ])
        
        # Call with composite handler
        response = llm.invoke(
            "List three programming languages.",
            streaming_handler=handler
        )
        
        print(f"\n✓ Token count from accumulator: {len(accumulator_handler.tokens)}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_metis_with_handler():
    """Test Metis wrapper with streaming handler."""
    print("\n" + "="*60)
    print("Test 7: Metis Wrapper with Console Handler")
    print("="*60)
    print("This tests streaming with Metis wrapper.\n")
    
    try:
        llm = MetisWrapper(
            model_name="gpt-3.5-turbo-0125",
            temperature=0.1,
            stream=True
        )
        
        handler = ConsoleStreamingHandler(prefix="🟢 AI: ", suffix="\n")
        
        response = llm.invoke(
            "What is 5 + 3?",
            streaming_handler=handler
        )
        
        print(f"✓ Complete response received")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_default_handler():
    """Test with default handler (no handler specified)."""
    print("\n" + "="*60)
    print("Test 8: Default Handler (Logging)")
    print("="*60)
    print("When no handler is specified, LoggingStreamingHandler is used.\n")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        # No handler specified - will use default LoggingStreamingHandler
        print("Generating response with default handler...")
        response = llm.invoke("What is the speed of light?")
        
        print(f"✓ Response: {response}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


def test_custom_handler():
    """Test with a custom handler implementation."""
    print("\n" + "="*60)
    print("Test 9: Custom Handler Implementation")
    print("="*60)
    print("This shows how to create a custom handler.\n")
    
    from streaming_handler import StreamingHandler
    
    class ProgressBarHandler(StreamingHandler):
        """Custom handler that shows a progress indicator."""
        
        def __init__(self):
            self.token_count = 0
        
        def on_llm_start(self, model, messages):
            print(f"🔄 Generating with {model}...")
            self.token_count = 0
        
        def on_llm_new_token(self, token, **kwargs):
            self.token_count += 1
            if self.token_count % 3 == 0:
                print("█", end='', flush=True)
        
        def on_llm_end(self, response, **kwargs):
            print(f"\n✅ Done! Generated {self.token_count} tokens")
            print(f"📝 Response: {response[:100]}...")
        
        def on_llm_error(self, error, **kwargs):
            print(f"\n❌ Error: {error}")
    
    try:
        llm = GroqWrapper(
            model_name="llama-3.1-8b-instant",
            temperature=0.1,
            stream=True
        )
        
        handler = ProgressBarHandler()
        
        response = llm.invoke(
            "Write a haiku about programming.",
            streaming_handler=handler
        )
        
    except Exception as e:
        print(f"\n✗ Error: {e}")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("🎯 LLM Wrapper Streaming Handler Tests")
    print("="*60)
    
    # Run all tests
    test_console_handler()
    test_instance_handler()
    test_callback_handler()
    test_accumulator_handler()
    test_logging_handler()
    test_composite_handler()
    test_metis_with_handler()
    test_default_handler()
    test_custom_handler()
    
    print("\n" + "="*60)
    print("✨ All tests completed!")
    print("="*60 + "\n")

