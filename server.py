#!/usr/bin/env python3
"""
BANGER Server — Flask + yt-dlp backend
Deploy on Render.com for free cross-device streaming
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import subprocess
import json
import os

app = Flask(__name__)
CORS(app)

def check_ytdlp():
    try:
        subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
        return True
    except:
        return False


@app.route("/ping")
def ping():
    return jsonify({"status": "ok", "message": "BANGER server running 🔥"})


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "No query"}), 400

    try:
        cmd = [
            "yt-dlp",
            f"ytsearch10:{query}",
            "--dump-json",
            "--flat-playlist",
            "--no-warnings",
            "--quiet",
            "--extractor-args", "youtube:skip=dash,hls",
            "--no-check-certificates"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=25)
        tracks = []
        for line in result.stdout.strip().split("\n"):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                duration = item.get("duration")
                if duration and duration > 600:
                    continue
                tracks.append({
                    "id": item.get("id"),
                    "title": item.get("title", "Unknown"),
                    "artist": item.get("uploader", item.get("channel", "Unknown")),
                    "duration": duration,
                    "thumbnail": item.get("thumbnail") or f"https://i.ytimg.com/vi/{item.get('id')}/mqdefault.jpg",
                    "url": f"https://youtube.com/watch?v={item.get('id')}"
                })
            except:
                continue
        return jsonify({"results": tracks})
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Search timed out"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/stream")
def stream():
    video_id = request.args.get("id", "").strip()
    if not video_id:
        return jsonify({"error": "No video id"}), 400

    try:
        cmd = [
            "yt-dlp",
            f"https://youtube.com/watch?v={video_id}",
            "--get-url",
            "-f", "bestaudio/best",
            "--no-warnings",
            "--quiet",
            "--no-check-certificates"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        stream_url = result.stdout.strip().split("\n")[0]
        if not stream_url:
            return jsonify({"error": "Could not get stream"}), 500
        return jsonify({"stream_url": stream_url})
    except subprocess.TimeoutExpired:
        return jsonify({"error": "Timed out"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 9842))
    print(f"\n  BANGER Server running on port {port}\n")
    app.run(host="0.0.0.0", port=port)
