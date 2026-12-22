Sound Harbor 2.1.0 for Windows
Audio editing and narrated picture-frame video

Extract the entire ZIP. Install 64-bit Python 3.12 or 3.13 if needed.
Run Setup.bat with an internet connection. Accept the FFmpeg installation
if needed. If unavailable, install FFmpeg and FFprobe on PATH or put both
executables in %LOCALAPPDATA%\SoundHarbor\versions\2.1.0\ffmpeg\bin.
Use the Sound Harbor desktop shortcut. F1 opens this guide.

Add songs from your computer to My Music
Press Control Shift L from the main window. Select one or more files in
the Windows file picker and choose Open. Use Control A for all files in
the folder or Shift and the arrow keys for a range. Supported formats
include MP3, WAV, FLAC, M4A, AAC, OGG, WMA, Opus, AIF, AIFF and MP4
with audio. Use files that can be decoded by FFmpeg.

After import, dismiss the summary. Focus moves to the track dropdown.
Use arrows to select a song. Alt P previews up to 30 seconds. Alt S stops.
Alt A adds the selected song to the project. In the settings dialog,
adjust volume, start time, trim and fades, then choose OK. Imported songs
start at 20 percent with repeat off. Select Foreground and raise volume
for lead audio. Press Escape to leave the library without adding a track.
Imported music stays available even if you close the project without saving.

To reuse a song, press Control L and choose My Music under Library type.
Tab through Category to the track dropdown. Alt I imports more files.
Control I and Control B still add files to just the current project.
Control Delete only removes a project track. It leaves the library intact.

Sound Harbor keeps a local copy of each file, including the full video
for MP4 imports. Keep enough free space. Exact duplicates are skipped.
Different files with the same name have a short ID in the dropdown.
Moving originals after import does not affect library tracks. Your library
is stored outside the installation in %LOCALAPPDATA%\SoundHarbor\My Music.
Back up this entire folder along with your project files to move computers.
Library copies stay on this computer. No songs are uploaded. The built-in
sample license does not apply to your imports.

Screen reader quick start
Use Windows desktop commands with JAWS or NVDA. Alt A opens Actions.
Use Up or Down Arrow and Enter to run a command. Tab moves forward.
Shift Tab moves back. Space toggles checkboxes. Escape dismisses dialogs.
F2 opens project status. F3 opens selected track details. Use Control Home
then arrows to review the read-only text. JAWS Insert Up Arrow or NVDA
key plus Up Arrow in desktop layout reads the current line. Escape returns.
F4 focuses tracks, or Add main audio if empty. Up and Down select tracks.
F8 cancels an active export. F1 opens this text manual.
These shortcuts belong to the editor window. After a preview, Alt Tab
back from your media player. Close any dialog before using shortcuts.

Build a five-track mix
1. Press Control I to import your narration or main recording. Choose OK.
2. Press Control L for the built-in library. Tab through Library type,
Category and Sample. Use Alt Down Arrow to open each dropdown, arrows
to browse and Enter to confirm. The music titles include beats per minute.
3. Alt P previews the sample. Alt S stops it. Alt A adds it as a new
track and opens its own settings. Choose OK to keep it. Escape cancels.
4. Repeat to add more tracks. For example try Soul keys at 20 percent,
Rain at 10 percent, Shoreline at 8 percent and Glass chimes at 12 percent.
Place the chimes at second 5 and uncheck Repeat to play them only once.
Each addition is independent, even if you choose the same sound twice.
5. Press F4, then Up or Down Arrow to select any track. Control E edits
only that track. Control Shift P auditions the selected edited clip once,
without the wait before it starts. Control U toggles mute. Muted tracks
are kept in the project but excluded from the mix and its duration.
6. Control P previews the mix. Control S saves your editable project.
7. Control Shift M activates Layer all tracks and save. Choose MP3 or WAV
for a single audio file. Choose MP4 if you have attached a video.
Choose the destination and wait for the saved-file message. Your editable
tracks remain intact. The mixer supports more than five tracks. Disk
space, memory and the Windows command length limit very large mixes.

The 256 synthesized soundscapes and 243 instrumental samples are included
offline. Built-in items start as repeating background tracks at 20 percent.
Samples.txt lists every title, duration and the royalty-free use terms.

Audio only
Press Control I for a voice recording or main audio. In the dialog use
Tab and Shift Tab to move. Use the arrow keys or type numbers.
Skip removes time from the beginning. Seconds to keep sets the duration
after skipping. Zero keeps everything left. Place at sets when it starts.
For example, skip 5, keep 10, place at 2 plays seconds 5 through 15
of the original starting two seconds into the project. Set volume,
fade in and fade out, then choose OK. Originals are unchanged.
Import a file twice with different trims and start times to cut a middle
section. Tracks overlap unless you give them different start times.

Control B adds your own music or ambient recordings at 20 percent.
Check Repeat to fill the project. Fade out applies at the end of the
repeated sound. Audio-only length follows the latest clip end before
repetition. To make a longer mix, add a longer main track.
The checkbox below the list lowers backgrounds during main audio,
including any existing audio in a video. Uncheck it for steady levels.
Use arrows in the list and Control E to edit. Control Delete removes
the selected clip from the project. Control P renders an audio preview
in your default player. Close the player before exiting.
Control M saves MP3. Control W saves WAV. Choose a folder and name.
Control S saves an editable .shpjson project. Keep source files in
place. Control O reopens it. Control N starts over.

Picture frame
Export a narrated MP4 in your slideshow program first. In Sound Harbor
press Control Shift I to attach that MP4. Its first audio stream is
included automatically. Avoid adding the same narration twice.
Control D detaches the video. While attached, the video determines
the duration. Audio beyond the end is cut. Control P previews the mix.
Press Control Shift F and select the USB drive or a local folder.
The default file is FRAME.mp4, 720p H.264 with stereo AAC. The program
checks stream durations and verifies the staged copy before replacing
the destination. Wait for completion and safely eject the drive.
On the frame select USB video playback and turn up the volume.
Test a short video first. Some frames only show photos or have video
duration, file size, USB format or sound restrictions. No drive is formatted.

Use short projects with ample free disk space for temporary WAV files.
Use existing audio files for narration. This version does not record a microphone or create slides from photos.
