# AI Video Generation Pipeline

## Overview
This project builds an automated AI video generation system.

Pipeline:
1. AI generates topic
2. AI writes structured script using Groq
3. AI generates voiceover using Edge-TTS
4. Stock videos fetched via Pexels API
5. MoviePy combines everything into final MP4

## Tools Used
- Python
- Groq API
- Edge-TTS
- Pexels API
- MoviePy
- FFmpeg

## How to Run

pip install -r requirements.txt

python main.py
