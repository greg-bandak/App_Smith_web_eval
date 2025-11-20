#!/usr/bin/env python3
"""Test script to check available OpenAI models"""

import os
from dotenv import load_dotenv
import openai

load_dotenv()

client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

print("Fetching available models from OpenAI...\n")

try:
    models = client.models.list()

    # Filter for GPT models
    gpt_models = [m for m in models.data if 'gpt' in m.id.lower()]

    print("Available GPT models:")
    print("-" * 60)
    for model in sorted(gpt_models, key=lambda x: x.id):
        print(f"  {model.id}")

    print("\n" + "=" * 60)
    print("Testing gpt-5-mini-2025-08-07...")
    print("=" * 60)

    # Test the specific model
    try:
        response = client.chat.completions.create(
            model="gpt-5-mini-2025-08-07",
            messages=[{"role": "user", "content": "Say 'test' and nothing else"}],
            max_completion_tokens=10
        )
        print(f"✅ Model works!")
        print(f"Response: {response.choices[0].message.content}")
        print(f"Finish reason: {response.choices[0].finish_reason}")
    except Exception as e:
        print(f"❌ Model failed: {e}")

        # Try alternative model names
        alternatives = ["gpt-5-mini", "gpt-4o", "gpt-4o-mini"]
        print("\nTrying alternative models:")
        for alt_model in alternatives:
            try:
                response = client.chat.completions.create(
                    model=alt_model,
                    messages=[{"role": "user", "content": "test"}],
                    max_completion_tokens=10
                )
                print(f"  ✅ {alt_model} works: {response.choices[0].message.content}")
            except Exception as alt_e:
                print(f"  ❌ {alt_model} failed: {alt_e}")

except Exception as e:
    print(f"Error: {e}")
