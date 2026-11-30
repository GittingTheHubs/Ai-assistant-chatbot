# AI IT Solution Consultant Chatbot

## Setup (Python 3.14)

1. `python -m venv venv`
2. `venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. Install Ollama from https://ollama.com/download
5. `ollama pull qwen2.5:7b`
6. `ollama pull bge-m3`

## Run

`streamlit run chat_app.py`

The first run builds the vector database (720 products), so it starts slowly.
On a 6 GB GPU set `EMBED_ON_CPU=1` first, so Ollama does not swap the two models on every question.

## Test

Offline, no Ollama needed:

- `python test_ict68.py`
- `python test_recommend.py`
- `python test_compare.py`

Retrieval quality, needs Ollama: `python eval/recall_at_k.py`
