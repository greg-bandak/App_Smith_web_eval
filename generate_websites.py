#!/usr/bin/env python3
"""
Website Generator using Multiple AI Models
Reads prompts from Excel and generates HTML using OpenAI, Claude, and Gemini
"""

import os
import pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
import anthropic
import openai
import google.generativeai as genai
from typing import Dict, Tuple

# Load environment variables
load_dotenv()

# Configuration
OUTPUT_DIR = Path("output")
INPUT_FILE = "Input sheet.xlsx"

# Model configurations
MODELS = {
    "Claude Sonnet": {
        "client_type": "anthropic",
        "model_id": "claude-sonnet-4-5"
    },
    "Gemini Flash": {
        "client_type": "gemini",
        "model_id": "gemini-2.5-flash"
    },
    "GPT-5-mini": {
        "client_type": "openai",
        "model_id": "gpt-5-mini-2025-08-07"
    }
}


def initialize_clients():
    """Initialize API clients"""
    clients = {}

    # OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        clients["openai"] = openai.OpenAI(api_key=openai_key)
    else:
        print("⚠️  Warning: OPENAI_API_KEY not found in .env")

    # Anthropic (Claude)
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key:
        clients["anthropic"] = anthropic.Anthropic(api_key=anthropic_key)
    else:
        print("⚠️  Warning: ANTHROPIC_API_KEY not found in .env")

    # Google (Gemini)
    google_key = os.getenv("GOOGLE_API_KEY")
    if google_key:
        genai.configure(api_key=google_key)
        clients["gemini"] = genai
    else:
        print("⚠️  Warning: GOOGLE_API_KEY not found in .env")

    return clients


def call_claude(client, model_id: str, prompt: str) -> str:
    """Call Claude API with minimal wrapping"""
    wrapped_prompt = f"{prompt}\n\nYour output must be ONLY valid HTML code. Do not include any explanations, markdown formatting, or other text - just output the complete HTML code for the website."
    response = client.messages.create(
        model=model_id,
        max_tokens=8000,
        messages=[
            {"role": "user", "content": wrapped_prompt}
        ]
    )
    return response.content[0].text


def call_openai(client, model_id: str, prompt: str) -> str:
    """Call OpenAI API with minimal wrapping"""
    wrapped_prompt = f"{prompt}\n\nYour output must be ONLY valid HTML code. Do not include any explanations, markdown formatting, or other text - just output the complete HTML code for the website."

    print(f"    [DEBUG] OpenAI model_id: {model_id}")

    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "user", "content": wrapped_prompt}
        ],
        max_completion_tokens=16000  # Increased for reasoning models like GPT-5
    )

    content = response.choices[0].message.content
    print(f"    [DEBUG] OpenAI response length: {len(content) if content else 0} chars")
    print(f"    [DEBUG] OpenAI response preview: {content[:100] if content else 'EMPTY'}")

    return content


def call_gemini(client, model_id: str, prompt: str) -> str:
    """Call Gemini API with minimal wrapping"""
    wrapped_prompt = f"{prompt}\n\nYour output must be ONLY valid HTML code. Do not include any explanations, markdown formatting, or other text - just output the complete HTML code for the website."
    model = client.GenerativeModel(model_id)
    response = model.generate_content(wrapped_prompt)
    return response.text


def generate_with_model(
    clients: Dict,
    model_name: str,
    model_config: Dict,
    prompt: str,
    number: int,
    company: str
) -> Tuple[str, str, str, str]:
    """
    Generate HTML with a specific model
    Returns: (model_name, filename, status, error_message)
    status can be: "success", "skipped", "failed"
    """
    # Check if output file already exists
    filename = f"{number} - {company} - {model_name}.html"
    filepath = OUTPUT_DIR / filename

    if filepath.exists():
        return (model_name, filename, "skipped", "")

    try:
        client_type = model_config["client_type"]
        model_id = model_config["model_id"]

        if client_type not in clients:
            return (model_name, "", "failed", f"API key not configured for {client_type}")

        # Call the appropriate API
        if client_type == "anthropic":
            content = call_claude(clients[client_type], model_id, prompt)
        elif client_type == "openai":
            content = call_openai(clients[client_type], model_id, prompt)
        elif client_type == "gemini":
            content = call_gemini(clients[client_type], model_id, prompt)
        else:
            return (model_name, "", "failed", f"Unknown client type: {client_type}")

        # Debug: Check content before processing
        print(f"    [DEBUG] Content received (length: {len(content) if content else 0})")

        # Ensure content is wrapped in HTML if not already
        if content and not content.strip().lower().startswith("<!doctype") and not content.strip().lower().startswith("<html"):
            # Extract HTML if it's wrapped in markdown code blocks
            if "```html" in content:
                content = content.split("```html")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

        # Debug: Check content before saving
        print(f"    [DEBUG] Content to save (length: {len(content) if content else 0})")

        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            if content:
                f.write(content)
            else:
                print(f"    [WARNING] Content is empty or None for {model_name}!")

        return (model_name, filename, "success", "")

    except Exception as e:
        return (model_name, "", "failed", str(e))


def process_row(clients: Dict, row: pd.Series) -> list:
    """Process a single row and generate HTML with all models in parallel"""
    number = int(row['#'])
    company = row['Company']
    description = row['Description']

    print(f"\n🔄 Processing #{number} - {company}")

    results = []

    # Use ThreadPoolExecutor to call all models in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {}

        for model_name, model_config in MODELS.items():
            future = executor.submit(
                generate_with_model,
                clients,
                model_name,
                model_config,
                description,
                number,
                company
            )
            futures[future] = model_name

        # Collect results as they complete
        for future in as_completed(futures):
            model_name, filename, status, error = future.result()

            # Determine display status
            if status == "success":
                display_status = '✅ Success'
                icon = '✅'
            elif status == "skipped":
                display_status = '⏭️  Skipped'
                icon = '⏭️'
            else:  # failed
                display_status = '❌ Failed'
                icon = '❌'

            results.append({
                'Number': number,
                'Company': company,
                'Model': model_name,
                'Status': display_status,
                'Filename': filename,
                'Error': error
            })

            if status == "success":
                print(f"  ✅ {model_name}: {filename}")
            elif status == "skipped":
                print(f"  ⏭️  {model_name}: {filename} (already exists)")
            else:
                print(f"  ❌ {model_name}: {error}")

    return results


def main():
    """Main execution function"""
    print("🚀 Website Generator - Multi-Model HTML Generation\n")

    # Create output directory
    OUTPUT_DIR.mkdir(exist_ok=True)
    print(f"📁 Output directory: {OUTPUT_DIR.absolute()}\n")

    # Initialize clients
    print("🔌 Initializing API clients...")
    clients = initialize_clients()
    print()

    # Read input sheet
    print(f"📖 Reading input file: {INPUT_FILE}")
    df = pd.read_excel(INPUT_FILE)
    print(f"   Found {len(df)} rows to process\n")

    # Process all rows
    all_results = []
    for _, row in df.iterrows():
        results = process_row(clients, row)
        all_results.extend(results)

    # Create summary table
    print("\n" + "="*80)
    print("📊 SUMMARY TABLE")
    print("="*80 + "\n")

    results_df = pd.DataFrame(all_results)

    # Print summary grouped by row
    for number in results_df['Number'].unique():
        row_results = results_df[results_df['Number'] == number]
        company = row_results.iloc[0]['Company']
        print(f"\n#{number} - {company}")
        print("-" * 60)

        for _, result in row_results.iterrows():
            if result['Status'] == '✅ Success':
                status_icon = '✅'
            elif result['Status'] == '⏭️  Skipped':
                status_icon = '⏭️'
            else:
                status_icon = '❌'
            print(f"  {status_icon} {result['Model']:15} | {result['Status']:12} | {result['Filename']}")
            if result['Error']:
                print(f"     Error: {result['Error']}")

    # Print overall statistics
    total = len(all_results)
    successes = len(results_df[results_df['Status'] == '✅ Success'])
    skipped = len(results_df[results_df['Status'] == '⏭️  Skipped'])
    failures = len(results_df[results_df['Status'] == '❌ Failed'])

    print(f"\n{'='*80}")
    print(f"📈 OVERALL STATISTICS")
    print(f"{'='*80}")
    print(f"Total: {total}")
    print(f"Successful: {successes} ({successes/total*100:.1f}%)")
    print(f"Skipped: {skipped} ({skipped/total*100:.1f}%)")
    print(f"Failed: {failures} ({failures/total*100:.1f}%)")
    print(f"\n✨ Done! Check the '{OUTPUT_DIR}' folder for generated HTML files.\n")


if __name__ == "__main__":
    main()
