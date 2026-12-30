# Bad Apple inside Super Mario Bros.

Plays Bad Apple, picture and sound, on an unmodified `Super Mario Bros. (World)` ROM. Nothing is
patched or poked into memory: everything goes in through the two controller ports, from power-on.
Runs in Mesen 2.1.1; not tried on a real console.

## How
1. The public 3416-frame run (`third_party/`) reaches a bug in World 1-2 that makes the game execute
   the two controller bytes as code, once per frame.
2. One instruction per frame writes a 44-byte loader into zero page (`ba/bootstrap.py`, `asm/stub.py`).
3. The loader reads the player (`asm/player.py`) from the controller ports and runs it.
4. The player streams tiles and audio: 20x15 tiles at 30 fps, 7-bit sound at about 15.6 kHz.
   The tiles are the ones already in the game.

## What "controller input" means here
Once the player runs, it reads the ports about 1,700 times a frame and expects new data on **every**
read, without latching. A normal controller cannot do that. It takes an emulator script, as here, or
custom hardware.

**This version would not work on a real NES.** It uses data lines D0 and D1, and the US NES does not
wire D1 to its controller ports. Everything shown is Mesen's emulation.

## Use
Needs Linux x86_64 (tested on Ubuntu), Python 3, `ffmpeg`, `curl`, and your own ROM.
```sh
sh setup.sh                                   # Mesen and Python packages into /tmp/badapple
export SMB_ROM="/path/to/Super Mario Bros. (World).nes"
V=/tmp/badapple/venv/bin/python
$V build.py video.mp4                         # controller input into /tmp/badapple/out
$V capture.py                                 # records /tmp/badapple/out/badapple.mp4
$V replay.py                                  # live in the Mesen window (windowed mode)
$V -m unittest discover tests                 # about 10 minutes
```
No ROM, video or music is included.

## About the recording
- The game runs at normal speed up to the bug; the code injection is shown at 4x.
- The strip under the screen shows the controllers. During Bad Apple it shows only the first eight
  reads of each frame, as a sample of the data.
- The picture is Mesen's screen. The published video's sound is Mesen's own, recorded live with
  `recording/record.py` and put on the picture with `recording/splice.py`, which also cuts out three
  short stalls in that recording. `capture.py` on its own rebuilds an approximation of the sound
  (`ba/apu.py` for the game, the values written to the audio output for Bad Apple).
- The two `recording/` scripts are one-offs: they name my laptop's audio device, and the stall
  positions belong to that one recording.

## Credits
The run that reaches the bug is from [ratnes](https://github.com/mikolalysenko/ratnes) by Mikola
Lysenko, building on HappyLee's work; see `third_party/CREDITS.md`. Bad Apple inside Super Mario
Bros. was done first by OnehundredthCoin ([TASVideos 8991](https://tasvideos.org/8991S)), with a
cartridge swap; this version needs none.
