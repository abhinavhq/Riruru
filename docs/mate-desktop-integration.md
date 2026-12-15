# Riruru desktop companion from the Mate Engine reference

## Source inspection

`D:\mate` contains a packaged Unity application (`MateEngineX.exe`), Unity assets,
compiled managed/native DLLs, language bundles and a 2 GB Llama 3.2 GGUF model.
It does not contain the Unity project source or reusable VRM avatar files. The
readable files describe a custom dance AssetBundle format, a disabled Chibi Mode
configuration, and empty mod folders for drag and hover reactions. DLL and asset
contents cannot be reliably inferred from those filenames. The Unity executable,
game assets, bundled model and native plugins were not copied into Riruru.

## Implemented in Riruru

Riruru's `--desktop` mode now opens its own Crimson Orchid VRM as a transparent,
frameless, always-on-top Windows companion. The toolbar has a dedicated drag area,
voice activation, pin/unpin, compact/normal size, full studio, minimize and close.
Double-click the avatar to request an existing wave gesture. The character retains
Riruru's existing idle motion, expression engine, speech lip sync and wardrobe.
The floating view removes the studio backdrop and floor shadow so the desktop is
visible behind the character. It uses the existing Lite quality setting and does
not request camera or screen capture at startup.

## Reference capabilities and limits

| Mate folder clue | Riruru status |
|---|---|
| Floating desktop character and drag mode folders | Native desktop host and drag toolbar implemented |
| Hover reaction mod folders | Existing gestures and a double-click wave; hover mod API is not available |
| Chibi Mode JSON | No chibi body deformation yet; applying arbitrary bone scales to the current rig could damage clothing |
| Custom dance README | Riruru has pose/motion previews; Unity `.unity3d` AssetBundles are not playable in Three.js |
| Bundled 3B GGUF and llama.cpp libraries | Riruru's configured chat providers remain; a 2 GB model plus renderer and speech would strain this 16 GB integrated-GPU laptop |
| Localization bundles, Steam/Discord DLLs, window capture plugin | Not transferred; bundle resources and proprietary runtime behavior are not an implementation specification |

## Run

```powershell
cd D:\riko_project-main\riko_project-main
.\.venv\Scripts\python.exe main.py --lite --tts kokoro --desktop
```

Install the optional desktop package if `webview` is missing:

```powershell
uv sync --extra desktop
```

Closing the floating window now stops the connected Python voice loop and local
server. The floating window uses the installed Microsoft Edge WebView2 runtime. The
speech backend and local server still run in the PowerShell process. Click the
speaker button once to allow web audio; say “Hey Riruru” for the voice loop.
The camera remains off unless enabled deliberately in the full studio.
