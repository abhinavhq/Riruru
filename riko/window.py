"""Optional floating desktop host for the same local 3D companion."""
import sys


def main():
    try:
        import webview
    except ImportError as exc:
        raise SystemExit("Install the desktop extra with uv sync --extra companion --extra desktop.") from exc
    if len(sys.argv) != 2 or not sys.argv[1].startswith("http://127.0.0.1:"):
        raise SystemExit("Supply Riruru's local preview URL.")
    webview.create_window("Riruru", sys.argv[1] + "&floating=1", width=430, height=720,
                          on_top=True, transparent=True, resizable=True, background_color="#18141c")
    webview.start()


if __name__ == "__main__":
    main()
