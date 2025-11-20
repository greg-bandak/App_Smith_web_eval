# Website Generator - Setup Instructions

## Quick Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API keys:**
   ```bash
   cp .env.template .env
   ```
   Then edit `.env` and add your API keys:
   - `OPENAI_API_KEY` - Get from https://platform.openai.com/api-keys
   - `ANTHROPIC_API_KEY` - Get from https://console.anthropic.com/
   - `GOOGLE_API_KEY` - Get from https://aistudio.google.com/apikey

3. **Run the generator:**
   ```bash
   python generate_websites.py
   ```

## How It Works

The script:
- Reads all rows from `Input sheet.xlsx`
- For each row, sends the Description to all 3 models **in parallel**
- Saves each response as HTML in the `output/` folder
- Filenames follow the pattern: `{#} - {Company} - {Model}.html`
- Displays a summary table of what succeeded/failed

## Models Used

- **Claude Sonnet 4.5** - Latest Claude model
- **Gemini 2.5 Flash** - Latest Gemini fast model
- **GPT-4o-mini** - Latest OpenAI mini model

## Output

All HTML files are saved to the `output/` folder with names like:
- `1 - Children Shoes - Claude Sonnet.html`
- `1 - Children Shoes - Gemini Flash.html`
- `1 - Children Shoes - GPT-4o-mini.html`
