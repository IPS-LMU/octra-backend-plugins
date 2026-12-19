from jsonmerge import merge
import sys
import os
import subprocess
import mimetypes
import json
from shutil import which
from lib.functions import remove_key, output_status_event
from lib.command import Command


class RunCommand(Command):
  inputs = []
  outputs = []
  task: any
  options: any

  default_options = {
    "$schema": "./preferences.schema.json",
    "version": "1.2.0",
    "conversion": {
      "output": {
        "targetFormat": "wav",
        "bitsPerSample": 16
      }
    }
  }

  # Mapping of format names (including legacy SoX names) to standard file extensions.
  FORMAT_TO_EXT: dict[str, str] = {
    # Ogg / Vorbis / Opus
    "vorbis": ".ogg",
    "ogg": ".ogg",
    "oga": ".oga",
    "opus": ".opus",

    # Lossy standard formats
    "mp3": ".mp3",
    "mp2": ".mp2",
    "aac": ".aac",
    "m4a": ".m4a",
    "wma": ".wma",
    "webm": ".webm",
    "ac3": ".ac3",
    "amr": ".amr",
    "amr_nb": ".amr",
    "amr-nb": ".amr",
    "amr_wb": ".awb",
    "amr-wb": ".awb",
    "gsm": ".gsm",
    "spx": ".spx",

    # Lossless / uncompressed formats
    "wav": ".wav",
    "wavpcm": ".wav",
    "flac": ".flac",
    "alac": ".m4a",
    "aiff": ".aiff",
    "aifc": ".aifc",
    "aif": ".aiff",
    "aiffc": ".aifc",
    "au": ".au",
    "snd": ".au",
    "caf": ".caf",
    "w64": ".w64",
    "rf64": ".wav",
    "wv": ".wv",
    "sph": ".sph",
    "nist": ".sph",
    "voc": ".voc",

    # Raw / headerless PCM formats
    "raw": ".raw",
    "pcm": ".raw",
    "s8": ".raw",
    "s16": ".raw",
    "s24": ".raw",
    "s32": ".raw",
    "u8": ".raw",
    "u16": ".raw",
    "u24": ".raw",
    "u32": ".raw",
    "f32": ".raw",
    "f64": ".raw",
    "al": ".al",
    "ul": ".ul",
  }

  EXT_TO_MIME: dict[str, str] = {
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".flac": "audio/flac",
    ".mp3": "audio/mpeg",
    ".mp2": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
    ".aifc": "audio/aiff",
    ".au": "audio/basic",
    ".webm": "audio/webm",
    ".wma": "audio/x-ms-wma",
    ".amr": "audio/amr",
    ".awb": "audio/amr-wb",
    ".caf": "audio/x-caf",
    ".w64": "audio/x-wav",
    ".wv": "audio/x-wavpack",
    ".ac3": "audio/ac3",
    ".spx": "audio/ogg",
  }

  SUPPORTED_AUDIO_EXTENSIONS: set[str] = set(FORMAT_TO_EXT.values()) | {
    ".mp4", ".mkv", ".mov", ".avi", ".3gp", ".3g2", ".m4b", ".mka", ".ts", ".m2ts", ".ogv",
  }

  PCM_LE_BY_BITS: dict[int, str] = {
    8: "pcm_u8",
    16: "pcm_s16le",
    24: "pcm_s24le",
    32: "pcm_s32le",
  }

  PCM_BE_BY_BITS: dict[int, str] = {
    8: "pcm_s8",
    16: "pcm_s16be",
    24: "pcm_s24be",
    32: "pcm_s32be",
  }

  RAW_FORMAT_MAP: dict[str, tuple[str, str]] = {
    "s8": ("s8", "pcm_s8"),
    "u8": ("u8", "pcm_u8"),
    "s16": ("s16le", "pcm_s16le"),
    "s24": ("s24le", "pcm_s24le"),
    "s32": ("s32le", "pcm_s32le"),
    "u16": ("u16le", "pcm_u16le"),
    "u24": ("u24le", "pcm_u24le"),
    "u32": ("u32le", "pcm_u32le"),
    "f32": ("f32le", "pcm_f32le"),
    "f64": ("f64le", "pcm_f64le"),
    "al": ("alaw", "pcm_alaw"),
    "ul": ("mulaw", "pcm_mulaw"),
  }

  def __init__(self, config, args) -> None:
    super().__init__(config, args)
    self._encoders_by_bin: dict[str, set[str]] = {}
    self.CONFIG["temp_dir"] = args.temp_dir
    options = json.loads(args.options)
    inputs = json.loads(args.inputs)
    outputs = json.loads(args.outputs)
    task = json.loads(args.task)

    self.options = remove_key(options, "$schema")
    self.options = remove_key(self.options, "version")
    self.inputs = inputs
    self.outputs = outputs
    self.task = task
    os.makedirs(self.CONFIG["temp_dir"], exist_ok=True)

    self.inputs.sort(key=lambda item: item["chain_index"], reverse=True)
    self.outputs.sort(key=lambda item: item["chain_index"], reverse=True)

    self.options = merge(self.default_options, self.options)

    self.validate_inputs()

  def get_ext_for_format(self, fmt: str) -> str:
    """Return the standard file extension for a given target format."""
    if not fmt:
      return ""
    normalized = fmt.lower().strip()
    return self.FORMAT_TO_EXT.get(normalized, f".{normalized}")

  def guess_mime_type(self, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext in self.EXT_TO_MIME:
      return self.EXT_TO_MIME[ext]
    guessed = mimetypes.guess_type(filename)[0]
    return guessed if guessed else "application/octet-stream"

  def is_audio_file(self, file: dict) -> bool:
    file_type = (file.get("type") or "").lower()
    if "audio" in file_type or file_type in ("application/ogg", "application/x-ogg"):
      return True
    name = file.get("name") or ""
    ext = os.path.splitext(name)[1].lower()
    return ext in self.SUPPORTED_AUDIO_EXTENSIONS

  def get_available_encoders(self, ffmpeg_bin: str) -> set[str]:
    if ffmpeg_bin in self._encoders_by_bin:
      return self._encoders_by_bin[ffmpeg_bin]
    encoders: set[str] = set()
    try:
      proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-encoders"],
        capture_output=True,
        text=True,
      )
      if proc.returncode == 0:
        for line in proc.stdout.splitlines():
          parts = line.strip().split()
          if len(parts) >= 2 and len(parts[0]) == 6 and parts[0][0] in ("A", "V", "S"):
            encoders.add(parts[1])
    except Exception:
      pass
    self._encoders_by_bin[ffmpeg_bin] = encoders
    return encoders

  def find_ffmpeg(self) -> str | None:
    """Find the best ffmpeg binary on PATH, preferring builds with libvorbis/libopus/libmp3lame."""
    preferred_encoders = ("libvorbis", "libopus", "libmp3lame")
    candidates: list[str] = []
    seen: set[str] = set()

    for directory in os.get_exec_path():
      if not directory:
        continue
      found = which("ffmpeg", path=directory)
      if found:
        real = os.path.realpath(found)
        if real not in seen:
          seen.add(real)
          candidates.append(found)

    if not candidates:
      fallback = which("ffmpeg")
      return fallback

    if len(candidates) == 1:
      return candidates[0]

    best_bin = candidates[0]
    best_score = -1
    for candidate in candidates:
      encoders = self.get_available_encoders(candidate)
      score = sum(1 for enc in preferred_encoders if enc in encoders)
      if score > best_score:
        best_score = score
        best_bin = candidate
        if score == len(preferred_encoders):
          break
    return best_bin

  def build_output_codec_args(self, ffmpeg_bin: str, target_format: str, output_options: dict) -> list[str]:
    fmt = (target_format or "wav").lower().strip()
    bits = output_options.get("bitsPerSample")
    bits_int = int(bits) if bits is not None else None
    sample_rate = output_options.get("sampleRate")
    sample_rate_int = int(sample_rate) if sample_rate is not None else None
    channels = output_options.get("channels")
    channels_int = int(channels) if channels is not None else None
    encoders = self.get_available_encoders(ffmpeg_bin)

    if fmt in ("wav", "wavpcm", "w64", "rf64"):
      args: list[str] = []
      if bits_int in self.PCM_LE_BY_BITS:
        args.extend(["-c:a", self.PCM_LE_BY_BITS[bits_int]])
      if fmt == "rf64":
        args.extend(["-rf64", "always"])
      return args

    if fmt in ("aiff", "aif", "aifc", "aiffc", "au", "snd"):
      if bits_int in self.PCM_BE_BY_BITS:
        return ["-c:a", self.PCM_BE_BY_BITS[bits_int]]
      return []

    if fmt == "flac":
      args = ["-c:a", "flac"]
      if bits_int == 16:
        args.extend(["-sample_fmt", "s16"])
      elif bits_int == 24:
        args.extend(["-sample_fmt", "s32", "-bits_per_raw_sample", "24"])
      elif bits_int == 32:
        args.extend(["-sample_fmt", "s32"])
      return args

    if fmt == "alac":
      return ["-c:a", "alac"]

    if fmt == "mp3":
      return ["-c:a", "libmp3lame"] if "libmp3lame" in encoders else []

    if fmt == "mp2":
      return ["-c:a", "mp2"]

    if fmt in ("aac", "m4a"):
      return ["-c:a", "aac"]

    if fmt in ("ogg", "oga"):
      if "libvorbis" in encoders:
        return ["-c:a", "libvorbis"]
      if "libopus" in encoders and (sample_rate_int is None or sample_rate_int in (8000, 12000, 16000, 24000, 48000)):
        return ["-c:a", "libopus"]
      if "opus" in encoders and (sample_rate_int is None or sample_rate_int == 48000):
        return ["-c:a", "opus", "-strict", "-2"]
      return []

    if fmt == "vorbis":
      if "libvorbis" in encoders:
        return ["-c:a", "libvorbis"]
      if "vorbis" in encoders:
        # FFmpeg's experimental built-in vorbis encoder only supports 2 channels.
        if channels_int is not None and channels_int != 2:
          raise ValueError(
            "The installed FFmpeg build does not include 'libvorbis', and FFmpeg's built-in 'vorbis' encoder "
            "only supports 2 channels. Please install an FFmpeg build with libvorbis support."
          )
        return ["-ac", "2", "-c:a", "vorbis", "-strict", "-2"]
      return []

    if fmt == "opus":
      if "libopus" in encoders:
        return ["-c:a", "libopus"]
      if "opus" in encoders:
        return ["-c:a", "opus", "-strict", "-2"]
      return []

    if fmt in ("amr", "amr-nb", "amr_nb"):
      return ["-c:a", "libopencore_amrnb"] if "libopencore_amrnb" in encoders else []

    if fmt in ("amr-wb", "amr_wb"):
      return ["-c:a", "libvo_amrwbenc"] if "libvo_amrwbenc" in encoders else []

    if fmt == "ac3":
      return ["-c:a", "ac3"]

    if fmt in ("raw", "pcm"):
      codec = self.PCM_LE_BY_BITS.get(bits_int or 16, "pcm_s16le")
      muxer = codec.replace("pcm_", "")
      return ["-f", muxer, "-c:a", codec]

    if fmt in self.RAW_FORMAT_MAP:
      muxer, codec = self.RAW_FORMAT_MAP[fmt]
      return ["-f", muxer, "-c:a", codec]

    return []

  def build_remix_filter(self, remix_channels) -> str | None:
    """Convert SoX-style 1-based channel indices (0 = silence) into an FFmpeg pan filter."""
    if not remix_channels:
      return None
    channel_specs = []
    for out_idx, ch in enumerate(remix_channels):
      ch_num = int(ch)
      if ch_num <= 0:
        channel_specs.append(f"c{out_idx}=0*c0")
      else:
        channel_specs.append(f"c{out_idx}=c{ch_num - 1}")
    count = len(remix_channels)
    layout = "mono" if count == 1 else ("stereo" if count == 2 else f"{count}c")
    return f"pan={layout}|" + "|".join(channel_specs)

  # use this function to validate inputs
  def validate_inputs(self):
    error = False

    if self.inputs is None or len(self.inputs) == 0:
      output_status_event("failed", 0, "Empty inputs.")
      error = True

    # check if all inputs have a name
    for i in range(0, len(self.inputs)):
      file = self.inputs[i]
      if "name" not in file:
        output_status_event("failed", 0, "Each input file must have a name.")
        error = True
        break

    if len(self.find_audio_files()) == 0:
      output_status_event("failed", 0, "Missing audio file.")
      error = True

    if error:
      sys.exit(1)

  def find_audio_files(self) -> list:
    results = []

    for i in range(self.task["chain_index"], -1, -1):
      self.logger.verbose(f"check chain_index {i}")
      inputs = [x for x in self.inputs if x["chain_index"] == i]
      outputs = [x for x in self.outputs if x["chain_index"] == i]
      foundOnes = False

      if i != self.task["chain_index"]:
        self.logger.verbose(f"{i} != {self.task['chain_index']}")
        # look for audiofile in outputs of this task
        for j in range(0, len(outputs)):
          self.logger.verbose(f"check output chain[{i}]{j}")
          file = outputs[j]
          if self.is_audio_file(file):
            results.append(file)
            foundOnes = True

      if foundOnes:
        break

      # no valid file in outputs, look into inputs
      for j in range(0, len(inputs)):
        self.logger.verbose(f"check input chain[{i}]{j}")
        file = inputs[j]
        if self.is_audio_file(file):
          results.append(file)
          foundOnes = True

      if foundOnes:
        break

    return results

  def run(self):
    ffmpeg_bin = self.find_ffmpeg()
    if ffmpeg_bin is None:
      output_status_event("failed", 0, "Missing ffmpeg. Please install ffmpeg and ensure it is in PATH.")
      sys.exit(1)

    progress = 0
    results = []
    audio_files = self.find_audio_files()

    if len(audio_files) == 0:
      output_status_event("failed", 0, "Can't find audio files.")
      sys.exit(1)

    for i in range(0, len(audio_files)):
      file = audio_files[i]
      temp_dir = self.CONFIG["temp_dir"]
      outputOptions = self.options["conversion"].get("output", {})
      targetFormat = outputOptions.get("targetFormat", "wav")
      output_status_event("processing", progress, f"Prepare ...{targetFormat}")

      fullname = file["name"]
      file_name = os.path.splitext(fullname)[0]
      extension = self.get_ext_for_format(targetFormat)
      newFullname = f"{file_name}{extension}"
      filePath = file["path"]
      outputPath = os.path.abspath(os.path.join(temp_dir, newFullname))

      progress = round(i / len(audio_files) * 100)
      output_status_event("processing", progress, f"Convert file '{fullname}' to '{newFullname}'...")

      calls = [
        ffmpeg_bin,
        "-y",
        "-nostdin",
        "-hide_banner",
        "-loglevel", "error",
        "-i", filePath,
        "-vn",
      ]

      effects = self.options["conversion"].get("effects", {})
      if "remix" in effects and effects["remix"]:
        pan_filter = self.build_remix_filter(effects["remix"])
        if pan_filter:
          calls.extend(["-af", pan_filter])

      if "sampleRate" in outputOptions and outputOptions["sampleRate"] is not None:
        calls.extend(["-ar", str(outputOptions["sampleRate"])])

      if "channels" in outputOptions and outputOptions["channels"] is not None:
        calls.extend(["-ac", str(outputOptions["channels"])])

      try:
        calls.extend(self.build_output_codec_args(ffmpeg_bin, targetFormat, outputOptions))
      except ValueError as err:
        output_status_event("failed", progress, str(err))
        sys.exit(1)
      calls.append(outputPath)

      output_status_event("processing", progress, f"Run script {' '.join(calls)}", results)
      proc = subprocess.run(calls, capture_output=True, text=True)

      if proc.returncode != 0:
        err_detail = (proc.stderr or proc.stdout or f"ffmpeg exited with code {proc.returncode}").strip()
        output_status_event("failed", progress, f"FFmpeg conversion failed for '{fullname}': {err_detail}")
        sys.exit(1)

      if not os.path.isfile(outputPath):
        output_status_event("failed", progress, f"FFmpeg did not produce output file '{outputPath}'.")
        sys.exit(1)

      results.append({
        "name": newFullname,
        "type": self.guess_mime_type(newFullname),
        "path": outputPath,
      })

    progress = 100
    output_status_event("success", progress, "Finished!", results)
