#!/usr/bin/env python3
"""Plan or encode the IronMan camera footage to size-capped HEVC MOV files."""

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


SOURCE = Path("/Volumes/008/IronMan")
DESTINATION = Path("/Volumes/archive-1/Movies/FinalCut projects/2026 IronMan/RAW but encoded")
VIDEO_EXTENSIONS = {".mov", ".mp4", ".m4v", ".mxf", ".mkv", ".avi", ".mts", ".m2ts", ".webm"}
GB = 1_000_000_000
TARGET_BYTES = 75 * GB
LIMIT_BYTES = 99 * GB
CRF = 21
MAX_VIDEO_KBPS = 60_000
SOURCE_ID_TAG = "com.homelab.encode-ironman.source-id"
LEGACY_MIN_FRAME_SSIM = 0.90
LEGACY_MIN_AVERAGE_SSIM = 0.97
COLOR_PARAMETERS = {
    "color_range": "range",
    "color_space": "colorspace",
    "color_primaries": "color_primaries",
    "color_transfer": "color_trc",
}


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)


def streams(media, kind):
    return [stream for stream in media["streams"] if stream["codec_type"] == kind]


def file_version(path):
    status = path.stat()
    return status.st_dev, status.st_ino, status.st_size, status.st_mtime_ns, status.st_ctime_ns


@dataclass
class Clip:
    source: Path
    relative_output: Path
    duration: float
    video: dict
    audio: list
    version: tuple

    @classmethod
    def read(cls, source, root):
        version = file_version(source)
        media = probe(source)
        videos = [video for video in streams(media, "video") if not video["disposition"]["attached_pic"]]
        if len(videos) != 1:
            raise ValueError(f"{source} must have exactly one camera video stream")
        duration = float(media["format"]["duration"])
        if not duration > 0:
            raise ValueError(f"Invalid duration for {source}")
        return cls(source, source.relative_to(root).with_suffix(".mov"),
                   duration, videos[0], streams(media, "audio"), version)

    def source_id(self):
        digest = hashlib.sha256()
        with self.source.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        if file_version(self.source) != self.version:
            raise ValueError(f"Source changed during this run: {self.source}")
        return digest.hexdigest()

    @property
    def timecode(self):
        return self.video.get("tags", {}).get("timecode")

    @property
    def audio_bytes(self):
        return self.duration * sum(int(track.get("bit_rate", 0)) for track in self.audio) / 8


def validate_output(path, clip, limit):
    if path.stat().st_size > limit:
        raise ValueError(f"{path} exceeds its {limit / 1e6:.1f} MB size allowance")
    media = probe(path)
    videos = streams(media, "video")
    if len(videos) != 1:
        raise ValueError(f"{path} has an unexpected number of video tracks")
    video = videos[0]
    required = {"codec_name": "hevc", "codec_tag_string": "hvc1", "pix_fmt": "yuv420p10le"}
    for key in ("width", "height", "avg_frame_rate", "nb_frames", "sample_aspect_ratio", *COLOR_PARAMETERS):
        if clip.video.get(key) not in (None, "N/A", "unknown"):
            required[key] = clip.video[key]
    for key, expected in required.items():
        if video.get(key) != expected:
            raise ValueError(f"{path} has {key}={video.get(key)!r}, expected {expected!r}")
    if abs(float(media["format"]["duration"]) - clip.duration) > 0.1:
        raise ValueError(f"{path} has an unexpected duration")
    audio = streams(media, "audio")
    if len(audio) != len(clip.audio):
        raise ValueError(f"{path} has an unexpected number of audio tracks")
    for original, encoded in zip(clip.audio, audio):
        for key in ("codec_name", "channels", "sample_rate"):
            if original.get(key) != encoded.get(key):
                raise ValueError(f"{path} has an unexpected audio {key}")
        if original.get("duration") and abs(float(original["duration"]) - float(encoded["duration"])) > 0.1:
            raise ValueError(f"{path} has an unexpected audio duration")
    if clip.timecode and not any(
        track.get("codec_tag_string") == "tmcd" and track.get("tags", {}).get("timecode") == clip.timecode
        for track in streams(media, "data")
    ):
        raise ValueError(f"{path} is missing the original camera timecode {clip.timecode}")
    return media["format"].get("tags", {})


def audio_hashes(path):
    return subprocess.check_output(
        ["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(path),
         "-map", "0:a", "-c:a", "copy", "-f", "streamhash", "-hash", "sha256", "-"],
    )


def verify_legacy_encode(clip, destination):
    frame_count = clip.video.get("nb_frames")
    if not frame_count or not frame_count.isdecimal():
        return "the source does not report a frame count"
    if clip.audio and audio_hashes(clip.source) != audio_hashes(destination):
        return "the audio checksums differ"

    comparison = (
        f"[0:{clip.video['index']}]format=yuv420p10le,settb=AVTB,setpts=PTS-STARTPTS[source];"
        "[1:v:0]settb=AVTB,setpts=PTS-STARTPTS[encoded];"
        "[source][encoded]ssim=stats_file=-:shortest=1:repeatlast=0:ts_sync_mode=nearest[comparison]"
    )
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-stats_period", "10",
         "-nostdin", "-xerror", "-err_detect", "explode", "-i", str(clip.source),
         "-err_detect", "explode", "-i", str(destination), "-filter_complex", comparison,
         "-map", "[comparison]", "-map", "1:a?", "-fps_mode", "passthrough", "-f", "null", "-"],
        check=True, stdout=subprocess.PIPE, text=True,
    )
    scores = [float(line.split("All:", 1)[1].split()[0])
              for line in result.stdout.splitlines() if line.startswith("n:")]
    if not scores or len(scores) != int(frame_count):
        return f"compared {len(scores)} of {frame_count} video frames"
    if not all(score >= LEGACY_MIN_FRAME_SSIM for score in scores):
        return f"at least one video frame scored below {LEGACY_MIN_FRAME_SSIM:.2f} SSIM"
    if sum(scores) / len(scores) < LEGACY_MIN_AVERAGE_SSIM:
        return f"average video similarity scored below {LEGACY_MIN_AVERAGE_SSIM:.2f} SSIM"
    return None


def remove_verified_source(clip, destination, limit, source_id=None):
    destination_version = file_version(destination)
    tags = validate_output(destination, clip, limit)
    encoded_source_id = tags.get(SOURCE_ID_TAG)
    if encoded_source_id and encoded_source_id != (source_id or clip.source_id()):
        print(f"Kept {clip.source}. The source checksum differs from the one saved in the encode.", flush=True)
        return
    if clip.source.is_symlink() or destination.is_symlink() or clip.source.samefile(destination):
        raise ValueError(f"Cannot safely remove {clip.source}: source and output must be separate regular files")
    if file_version(clip.source) != clip.version:
        raise ValueError(f"Source changed during this run: {clip.source}")
    if encoded_source_id:
        print(f"Checking full playback before removing {clip.relative_output}", flush=True)
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-xerror", "-err_detect", "explode",
             "-i", str(destination), "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"],
            check=True,
        )
    else:
        print(f"Comparing source and existing encode for {clip.relative_output}", flush=True)
        failure = verify_legacy_encode(clip, destination)
        if failure:
            print(f"Kept {clip.source} because {failure}.", flush=True)
            return
    with destination.open("rb") as encoded:
        os.fsync(encoded.fileno())
    if file_version(destination) != destination_version or file_version(clip.source) != clip.version:
        raise ValueError(f"Source or output changed during verification: {clip.relative_output}")
    clip.source.unlink()
    print(f"Removed source {clip.source}", flush=True)


def encode(clip, destination, maxrate, limit, source_id):
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.stem}-", suffix=".part.mov", dir=destination.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        timecode_options = ["-timecode", clip.timecode] if clip.timecode else []
        # Set color tags after pixel format conversion so the MOV and HEVC signal the same color.
        color_parameters = [
            f"{option}={clip.video[key]}" for key, option in COLOR_PARAMETERS.items()
            if clip.video.get(key) not in (None, "N/A", "unknown")
        ]
        video_filter = "format=yuv420p10le"
        if color_parameters:
            video_filter += ",setparams=" + ":".join(color_parameters)
        for rate in (maxrate, maxrate * 3 // 4, maxrate // 2):
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-stats_period", "5",
                 "-nostdin", "-xerror", "-y",
                 "-i", str(clip.source), "-map", f"0:{clip.video['index']}", "-map", "0:a?",
                 "-map_metadata", "0", "-map_chapters", "0",
                 "-metadata", f"{SOURCE_ID_TAG}={source_id}",
                 "-vf", video_filter, "-c:v", "libx265", "-preset", "medium", "-crf", str(CRF),
                 "-x265-params", f"log-level=error:keyint=120:vbv-maxrate={rate}:vbv-bufsize={rate}",
                 "-fps_mode", "passthrough", "-tag:v", "hvc1", "-c:a", "copy", *timecode_options,
                 "-movflags", "use_metadata_tags+write_colr", str(temporary)],
                check=True,
            )
            if temporary.stat().st_size <= limit:
                validate_output(temporary, clip, limit)
                if file_version(clip.source) != clip.version:
                    raise ValueError(f"Source changed during this run: {clip.source}")
                if destination.exists():
                    raise FileExistsError(destination)
                temporary.rename(destination)
                return
            print(f"Size allowance exceeded for {clip.relative_output}. Lowering the bitrate ceiling.", flush=True)
        raise ValueError(f"{clip.relative_output} still exceeds its size allowance after retries")
    finally:
        temporary.unlink(missing_ok=True)


def video_rate(clips, target_bytes):
    duration = sum(clip.duration for clip in clips)
    audio_bytes = sum(clip.audio_bytes for clip in clips)
    # Allow for MOV overhead before allocating the video rate in decimal kb/s.
    budget_rate = int((target_bytes * 0.99 - audio_bytes) * 8 / duration / 1000)
    return min(budget_rate, MAX_VIDEO_KBPS)


def encode_batch(clips, output, delete_source):
    with (output / ".encode-ironman.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        pending = []
        existing = []
        # Include outputs from previous runs whose originals have already been removed.
        total_bytes = sum(
            path.stat().st_size for path in output.rglob("*")
            if path.suffix.lower() == ".mov" and not path.name.startswith(".") and path.is_file()
        )
        if total_bytes > LIMIT_BYTES:
            raise ValueError(f"The destination already exceeds {LIMIT_BYTES / GB:.0f} GB")
        for clip in clips:
            destination = output / clip.relative_output
            if destination.exists():
                validate_output(destination, clip, LIMIT_BYTES)
                existing.append((clip, destination))
            else:
                pending.append(clip)

        if pending:
            remaining_bytes = LIMIT_BYTES - total_bytes
            remaining_duration = sum(clip.duration for clip in pending)
            maxrate = video_rate(pending, TARGET_BYTES - total_bytes)
            if maxrate <= 0:
                maxrate = video_rate(pending, remaining_bytes)
            if maxrate <= 0:
                raise ValueError("The remaining size allowance cannot accommodate the pending clips")

        for clip, destination in existing:
            print(f"Already verified {clip.relative_output}", flush=True)
            if delete_source:
                remove_verified_source(clip, destination, LIMIT_BYTES)

        for number, clip in enumerate(pending, 1):
            destination = output / clip.relative_output
            limit = int(remaining_bytes * clip.duration / remaining_duration)
            print(f"[{number}/{len(pending)}] {clip.relative_output}", flush=True)
            source_id = clip.source_id()
            encode(clip, destination, maxrate, limit, source_id)
            size = destination.stat().st_size
            total_bytes += size
            print(f"Saved {size / 1e6:.1f} MB. Batch total {total_bytes / GB:.2f} GB.", flush=True)
            if delete_source:
                remove_verified_source(clip, destination, limit, source_id)
        print(f"Processed {len(clips)} source clips. Destination total {total_bytes / GB:.2f} GB.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encode", action="store_true", help="write the HEVC files; default is a read-only plan")
    parser.add_argument("--delete-source", action="store_true",
                        help="permanently remove each original after its saved HEVC copy passes full verification")
    parser.add_argument("--input", type=Path, default=SOURCE, help="override the source directory")
    parser.add_argument("--output", type=Path, default=DESTINATION, help="override the destination directory")
    args = parser.parse_args()
    if args.delete_source and not args.encode:
        parser.error("--delete-source requires --encode")
    for executable in ("ffprobe", "ffmpeg"):
        if shutil.which(executable) is None:
            parser.error(f"{executable} is required")
    source, output = args.input.resolve(), args.output.resolve()
    if not source.is_dir():
        parser.error(f"Source directory is unavailable: {source}")
    if output == source or output.is_relative_to(source) or source.is_relative_to(output):
        parser.error("Use separate source and output directory trees")
    if not output.is_dir():
        parser.error(f"Destination directory is unavailable: {output}")

    clips = [
        Clip.read(path, source) for path in sorted(source.rglob("*"))
        if path.suffix.lower() in VIDEO_EXTENSIONS and not path.name.startswith(".") and path.is_file()
    ]
    if not clips:
        if args.delete_source:
            print(f"No source clips remaining in {source}.")
            return
        parser.error(f"No videos found in {source}")
    if len({str(clip.relative_output).casefold() for clip in clips}) != len(clips):
        parser.error("Multiple source clips would use the same output path")

    total_duration = sum(clip.duration for clip in clips)
    source_bytes = sum(clip.version[2] for clip in clips)
    audio_bytes = sum(clip.audio_bytes for clip in clips)
    maxrate = video_rate(clips, TARGET_BYTES)
    if maxrate <= 0:
        parser.error("The copied audio alone would consume the size budget")
    print(f"{len(clips)} clips, {total_duration / 60:.2f} minutes, {source_bytes / GB:.2f} GB source.")
    print(f"10-bit HEVC CRF {CRF}, max video rate {maxrate / 1000:.2f} Mb/s, {audio_bytes / GB:.2f} GB copied audio.")
    print(f"Target ceiling {TARGET_BYTES / GB:.0f} GB, enforced batch allowance {LIMIT_BYTES / GB:.0f} GB.")
    print(f"Destination: {output}", flush=True)
    if args.encode:
        encode_batch(clips, output, args.delete_source)
    else:
        print("Read-only plan. Pass --encode to start.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit("Stopped. Rerun --encode to resume from verified output files.") from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"{error}\n{error.stderr or ''}") from None
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
