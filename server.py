#!/usr/bin/env python3
"""
BANGER Server — Flask + yt-dlp backend with audio proxy
"""

from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import subprocess
import requests
import json
import os

app = Flask(__name__)
CORS(app)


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
    """Proxy the audio through our server to avoid CORS issues."""
    video_id = request.args.get("id", "").strip()
    if not video_id:
        return jsonify({"error": "No video id"}), 400

    try:
        # Get the direct stream URL from yt-dlp
        cmd = [
            "yt-dlp",
            f"https://youtube.com/watch?v={video_id}",
            "--get-url",
            "-f", "bestaudio[ext=m4a]/bestaudio/best",
            "--no-warnings",
            "--quiet",
            "--no-check-certificates"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        stream_url = result.stdout.strip().split("\n")[0]

        if not stream_url:
            return jsonify({"error": "Could not get stream"}), 500

        # Proxy the audio through our server
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.youtube.com/",
            "Origin": "https://www.youtube.com",
        }

        # Forward Range header if browser sends one (for seeking)
        if "Range" in request.headers:
            headers["Range"] = request.headers["Range"]

        upstream = requests.get(stream_url, headers=headers, stream=True, timeout=10)

        # Pick correct status code (200 or 206 for range requests)
        status = upstream.status_code

        def generate():
            for chunk in upstream.iter_content(chunk_size=8192):
                if chunk:
                    yield chunk

        response_headers = {
            "Content-Type": upstream.headers.get("Content-Type", "audio/mp4"),
            "Accept-Ranges": "bytes",
            "Access-Control-Allow-Origin": "*",
        }

        if "Content-Length" in upstream.headers:
            response_headers["Content-Length"] = upstream.headers["Content-Length"]
        if "Content-Range" in upstream.headers:
            response_headers["Content-Range"] = upstream.headers["Content-Range"]

        return Response(generate(), status=status, headers=response_headers)

    except subprocess.TimeoutExpired:
        return jsonify({"error": "Timed out getting stream"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 9842))
    print(f"\n  BANGER Server running on port {port}\n")
    app.run(host="0.0.0.0", port=port)
