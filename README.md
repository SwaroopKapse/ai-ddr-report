
# AI DDR Report Generator

This project reads:
1. Inspection Report PDF
2. Thermal Report PDF

and generates a **Detailed Diagnostic Report (DDR)** using an LLM.

## Setup

1. Install Python 3.9+
2. Install dependencies

pip install -r requirements.txt

3. Add your OpenAI API key

export OPENAI_API_KEY="your_key_here"

Windows (PowerShell):

$env:OPENAI_API_KEY="your_key_here"

4. Run the app

streamlit run app.py

Then open:
http://localhost:8501

Upload both PDFs and generate the DDR report.
