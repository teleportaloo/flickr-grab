#!/usr/bin/env python3
"""
Test script to demonstrate the rate limiter functionality.
"""

import time
from flickr_api_wrapper import RateLimiter


def test_rate_limiter():
    """Test the rate limiter with different configurations."""
    
    print("=" * 70)
    print("Testing Rate Limiter")
    print("=" * 70)
    
    # Test 1: Basic rate limiting (1 call per second)
    print("\nTest 1: Basic rate limiting (1 call/second, burst=2)")
    print("-" * 70)
    limiter = RateLimiter(calls_per_second=1.0, burst_size=2)
    
    start_time = time.time()
    for i in range(5):
        limiter.acquire()
        elapsed = time.time() - start_time
        print(f"  Call {i+1} at {elapsed:.2f}s")
    
    total_time = time.time() - start_time
    print(f"  Total time: {total_time:.2f}s (expected ~3s for 5 calls with burst)")
    
    # Test 2: Higher rate limit
    print("\nTest 2: Higher rate limit (2 calls/second, burst=4)")
    print("-" * 70)
    limiter2 = RateLimiter(calls_per_second=2.0, burst_size=4)
    
    start_time = time.time()
    for i in range(8):
        limiter2.acquire()
        elapsed = time.time() - start_time
        print(f"  Call {i+1} at {elapsed:.2f}s")
    
    total_time = time.time() - start_time
    print(f"  Total time: {total_time:.2f}s (expected ~2s for 8 calls with burst)")
    
    # Test 3: Non-blocking mode
    print("\nTest 3: Non-blocking mode")
    print("-" * 70)
    limiter3 = RateLimiter(calls_per_second=1.0, burst_size=2)
    
    # Use up burst
    limiter3.acquire()
    limiter3.acquire()
    
    # Try non-blocking (should fail)
    if limiter3.acquire(blocking=False):
        print("  ✓ Acquired token (unexpected)")
    else:
        print("  ✗ Token not available (expected)")
    
    # Wait a bit and try again
    time.sleep(1.1)
    if limiter3.acquire(blocking=False):
        print("  ✓ Acquired token after waiting (expected)")
    else:
        print("  ✗ Token still not available (unexpected)")
    
    # Test 4: Timeout mode
    print("\nTest 4: Timeout mode")
    print("-" * 70)
    limiter4 = RateLimiter(calls_per_second=1.0, burst_size=1)
    
    # Use up burst
    limiter4.acquire()
    
    # Try with short timeout (should fail)
    start = time.time()
    if limiter4.acquire(blocking=True, timeout=0.5):
        print("  ✓ Acquired token (unexpected)")
    else:
        elapsed = time.time() - start
        print(f"  ✗ Timeout after {elapsed:.2f}s (expected ~0.5s)")
    
    print("\n" + "=" * 70)
    print("Rate limiter tests complete!")
    print("=" * 70)


def test_decorator():
    """Test the rate limiter as a decorator."""
    
    print("\n\nTest 5: Rate limiter as decorator")
    print("=" * 70)
    
    limiter = RateLimiter(calls_per_second=2.0, burst_size=3)
    
    @limiter
    def api_call(call_num):
        return f"API call {call_num} completed"
    
    start_time = time.time()
    for i in range(6):
        result = api_call(i+1)
        elapsed = time.time() - start_time
        print(f"  {elapsed:.2f}s: {result}")
    
    total_time = time.time() - start_time
    print(f"\n  Total time: {total_time:.2f}s (expected ~1.5s for 6 calls)")


if __name__ == '__main__':
    test_rate_limiter()
    test_decorator()

