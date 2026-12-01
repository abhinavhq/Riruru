"""Media commands initiated by the user's voice or typed input."""
import re
from urllib.parse import parse_qs, urlsplit

import requests

from riko import viewer, web


def _video_id(link):
    url = urlsplit(link)
    host = url.hostname
    if host == "youtu.be":
        candidate = url.path.strip("/")
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        candidate = parse_qs(url.query).get("v", [""])[0]
        if url.path.startswith(("/shorts/", "/embed/")):
            candidate = url.path.split("/")[2]
    else:
        return None
    return candidate if re.fullmatch(r"[\w-]{11}", candidate, re.ASCII) else None


def reply(text):
    command = text.strip().rstrip(".!?")
    if command.casefold() in {"stop video", "close video", "show avatar"}:
        viewer.display("avatar")
        return "Back to the avatar, senpai."
    match = re.fullmatch(r"(?:(?:can|could|would) you |please )?play(?: video)? (.+)", command, re.I)
    if not match:
        return None
    request = match[1]
    try:
        address = web._url(request)
    except ValueError:
        address = None
    if address:
        video_id = _video_id(address.geturl())
        if video_id:
            viewer.display("youtube", video_id, "YouTube")
            return "The video is in the HUD, senpai."
        if address.path.lower().endswith((".mp4", ".webm", ".ogv")):
            try:
                web._public_addresses(address)
            except (OSError, ValueError):
                return "Use a public video link or choose a local file in the HUD, senpai."
            viewer.display("video", address.geturl(), "Video")
            return "The video is in the HUD, senpai."
        return "Try a YouTube link or a direct video URL, senpai."
    viewer.status("Finding your video")
    try:
        results = web._search("site:youtube.com/watch " + request)
        for title, url, _ in results:
            video_id = _video_id(url)
            if video_id:
                viewer.display("youtube", video_id, title)
                return "I found a video, senpai. It's in the HUD."
    except requests.RequestException:
        pass
    return "I couldn't find a playable video, senpai. You can give me a YouTube link."
