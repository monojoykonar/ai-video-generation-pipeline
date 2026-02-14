import asyncio
import sys
import requests
import json
import random
from groq import Groq
import edge_tts
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    concatenate_videoclips
)

# -----------------------
# API KEYS
# -----------------------
import os

PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")



# -----------------------
# Generate Structured Script (Scenes)
# -----------------------
def generate_script(topic):
    print("Generating structured script...")

    client = Groq(api_key=GROQ_API_KEY)

    prompt = f"""
Create a 2-minute YouTube narration about {topic}.

Return ONLY valid JSON:

{{
  "scenes": [
    {{"text": "Scene 1 narration"}},
    {{"text": "Scene 2 narration"}},
    {{"text": "Scene 3 narration"}},
    {{"text": "Scene 4 narration"}}
  ]
}}

Rules:
- Only JSON
- No explanation
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}]
    )

    content = response.choices[0].message.content.strip()

    if content.startswith("```"):
        content = content.split("```")[1]

    data = json.loads(content)
    return data["scenes"]


# -----------------------
# Generate Visual Keyword
# -----------------------
def generate_visual_keyword(scene_text):
    client = Groq(api_key=GROQ_API_KEY)

    prompt = f"""
From this narration text, generate a SHORT 2-3 word visual keyword.

Text:
{scene_text}

Only output the keyword.
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()


# -----------------------
# Voice Generation
# -----------------------
async def generate_voice(text, output_file):
    communicate = edge_tts.Communicate(text, "en-US-AriaNeural")
    await communicate.save(output_file)


# -----------------------
# Download Multiple Clips Per Scene
# -----------------------
def download_videos(keyword, scene_index):
    url = "https://api.pexels.com/videos/search"

    headers = {"Authorization": PEXELS_API_KEY}

    params = {
        "query": keyword,
        "per_page": 6,
        "orientation": "landscape",
        "size": "large"
    }

    response = requests.get(url, headers=headers, params=params)
    data = response.json()

    if "videos" not in data or len(data["videos"]) == 0:
        print("No videos found.")
        return []

    clip_files = []

    for i, video_data in enumerate(data["videos"][:6]):

        best_file = max(
            video_data["video_files"],
            key=lambda x: x.get("width", 0)
        )

        filename = f"scene_{scene_index}_clip_{i}.mp4"

        print(f"Downloading clip {i+1} for scene {scene_index+1}")

        video_binary = requests.get(best_file["link"]).content

        with open(filename, "wb") as f:
            f.write(video_binary)

        clip_files.append(filename)

    return clip_files


# -----------------------
# Combine Scenes with Fast-Paced Editing
# -----------------------
def combine_scenes(scene_video_groups, scene_audios):
    print("Creating dynamic fast-paced video...")

    final_scenes = []

    for video_files, audio_file in zip(scene_video_groups, scene_audios):

        audio = AudioFileClip(audio_file)
        scene_clips = []
        total_duration = 0

        while total_duration < audio.duration:

            for video_file in video_files:

                if total_duration >= audio.duration:
                    break

                clip = VideoFileClip(video_file).resize((1280, 720))

                # Random start offset (avoid repetitive opening frames)
                if clip.duration > 5:
                    start = random.uniform(0, clip.duration - 4)
                else:
                    start = 0

                duration = min(4, clip.duration - start)

                short_clip = clip.subclip(start, start + duration)

                # Add slight fade
                short_clip = short_clip.fadein(0.2).fadeout(0.2)

                scene_clips.append(short_clip)
                total_duration += duration

        scene_video = concatenate_videoclips(scene_clips, method="compose")
        scene_video = scene_video.subclip(0, audio.duration)
        scene_video = scene_video.set_audio(audio)

        final_scenes.append(scene_video)

    final_video = concatenate_videoclips(final_scenes, method="compose", padding=-0.2)

    final_video.write_videofile(
        "final_video.mp4",
        codec="libx264",
        audio_codec="aac",
        fps=30,
        threads=4
    )

    print("Professional fast-paced video created successfully!")


# -----------------------
# MAIN
# -----------------------
if __name__ == "__main__":

    if len(sys.argv) < 2:
        print("Please provide a topic.")
        sys.exit()

    topic = sys.argv[1]

    scenes = generate_script(topic)

    scene_audio_files = []
    scene_video_groups = []

    for i, scene in enumerate(scenes):

        print(f"\nProcessing Scene {i+1}")

        # Generate voice
        audio_file = f"scene_{i}.mp3"
        asyncio.run(generate_voice(scene["text"], audio_file))
        scene_audio_files.append(audio_file)

        # Generate keyword
        keyword = generate_visual_keyword(scene["text"])
        print(f"Visual keyword: {keyword}")

        # Download multiple clips
        clips = download_videos(keyword, i)
        scene_video_groups.append(clips)

    combine_scenes(scene_video_groups, scene_audio_files)
