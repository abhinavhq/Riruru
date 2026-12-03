"""Copy to a new file, edit it, and restart Riruru to load your local skill."""
TOOL = {
    "name": "greeting",
    "description": "Respond to the example plugin command.",
    "commands": [r"test my plugin"],
}


def handle(text, cfg):
    return "Your Riruru plugin is working, senpai."
