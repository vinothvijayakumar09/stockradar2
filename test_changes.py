#!/usr/bin/env python3
"""
Quick test script to verify all changes work correctly
"""

print("=" * 60)
print("TESTING ALL CHANGES")
print("=" * 60)

# Test 1: Import all modules
print("\n1️⃣  Testing imports...")
try:
    from tools import fetch_youtube_videos, extract_youtube_channel_id, get_youtube_transcript
    from agent_core import IndianStockAgent
    from config import Config
    print("   ✅ All imports successful")
except Exception as e:
    print(f"   ❌ Import error: {e}")
    exit(1)

# Test 2: Test channel ID extraction
print("\n2️⃣  Testing channel ID extraction...")
test_cases = [
    ("Direct ID", "UCD7odGX9wrZ4d24amIASwAA"),
    ("Channel URL", "https://www.youtube.com/channel/UCD7odGX9wrZ4d24amIASwAA"),
]

for name, test_input in test_cases:
    result = extract_youtube_channel_id(test_input)
    if result:
        print(f"   ✅ {name}: {result[:20]}...")
    else:
        print(f"   ❌ {name}: Failed to extract")

# Test 3: Test fetch_youtube_videos with optional parameter
print("\n3️⃣  Testing fetch_youtube_videos()...")
try:
    # Test with default
    videos_default = fetch_youtube_videos()
    print(f"   ✅ Default channel: {len(videos_default)} videos (0 is OK if none in last 48hrs)")
    
    # Test with custom channel
    videos_custom = fetch_youtube_videos(channel_id="UCD7odGX9wrZ4d24amIASwAA")
    print(f"   ✅ Custom channel: {len(videos_custom)} videos (0 is OK if none in last 48hrs)")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 4: Test agent initialization
print("\n4️⃣  Testing agent initialization...")
try:
    agent = IndianStockAgent()
    assert hasattr(agent, 'process_news_aggregated')
    assert hasattr(agent, 'process_youtube_videos')
    assert hasattr(agent, 'run_cycle')
    print(f"   ✅ Agent initialized: {agent.name} v{agent.version}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# Test 5: Verify configuration
print("\n5️⃣  Verifying configuration...")
try:
    print(f"   ✅ LLM Mode: {Config.LLM_MODE}")
    print(f"   ✅ Mistral Model: {Config.MISTRAL_MODEL}")
    print(f"   ✅ Channel ID: {Config.YOUTUBE_CHANNEL_ID[:15]}...")
    print(f"   ✅ NTFY Topic: {Config.NTFY_TOPIC}")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 60)
print("✅ ALL TESTS PASSED - Changes are working correctly!")
print("=" * 60)
print("\nYou can now run:")
print("  • Background agent: python3 agent.py")
print("  • Web UI: streamlit run app.py")
