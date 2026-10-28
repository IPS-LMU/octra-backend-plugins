from jsonmerge import merge
import sys
import gc
import torch
import numpy as np
import os
import re
import json

from whisperx.alignment import align, load_align_model
from whisperx.asr import load_model
from whisperx.audio import load_audio
from whisperx.diarize import DiarizationPipeline, assign_word_speakers
from whisperx.schema import AlignedTranscriptionResult, TranscriptionResult
from whisperx.utils import LANGUAGES, TO_LANGUAGE_CODE, get_writer
from whisperx.log_utils import get_logger
from whisperx.utils import WriteSRT, WriteVTT
from lib.functions import remove_key, output_status_event
from lib.command import Command
from lib.logger import Logger

class RunCommand(Command):
  inputs = []
  outputs = []
  task: any
  options: any
  temp_dir = ""
  CONFIG: any
  logger: Logger

  default_options = {
    "$schema": "./preferences.schema.json",
    "version": "1.0.0",
    "model": "small",
    "task": "transcribe",
    "language": None,
    "asr": {
      "beam_size": 5,
      "best_of": 5,
      "chunk_size": 30,
      "patience": 1,
      "length_penalty": 1,
      "temperature": 0,
      "temperature_increment_on_fallback": 0.2,
      "temperatures": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
      "compression_ratio_threshold": 2.4,
      "log_prob_threshold": -1.0,
      "no_speech_threshold": 0.6,
      "condition_on_previous_text": False,
      "prefix": None,
      "suppress_tokens": [-1],
      "suppress_numerals": False
    },
    "vad": {
      "vad_onset": 0.500,
      "vad_offset": 0.363
    },
    "alignment": {
      "enabled": True,
      "interpolate_method": "nearest",
      "return_char_alignments": False,
    },
    "diarization": {
      "enabled": True,
      "min_speakers": None,
      "num_speakers": None,
      "max_speakers": None
    },
    "export": {
      "output_format": ["srt", "vtt", "txt", "tsv", "json", "aud"],
      "max_line_width": None,
      "max_line_count": 2,
      "highlight_words": False,
    }
  }

  def __init__(self, config, options, inputs, outputs, task, verbose) -> None:
    super().__init__(config)

    self.options = remove_key(options, "$schema")
    self.options = remove_key(options, "version")
    self.inputs = inputs
    self.outputs = outputs
    self.task = task
    self.temp_dir = config["temp_dir"]
    os.makedirs(self.temp_dir, exist_ok=True)
    self.logger = Logger({
      "verbose": verbose,
      "format": "json"
    })

    self.inputs.sort(key=lambda input: input["chain_index"], reverse=True)
    self.outputs.sort(key=lambda input: input["chain_index"], reverse=True)

    schema = {
      "properties": {
        "alignment": {
          "mergeStrategy": "append"
        },
        "asr": {
          "mergeStrategy": "append"
        },
        "vad": {
          "mergeStrategy": "append"
        },
        "diarization": {
          "mergeStrategy": "append"
        },
        "export": {
          "mergeStrategy": "append"
        }
      }
    }

    self.options = merge(self.default_options, self.options)

    self.validate_inputs()

  # use this function to validate inputs
  def validate_inputs(self):
    error = False

    if self.inputs is None or len(self.inputs) == 0:
      output_status_event("failed", 0, "Empty inputs.")
      error = True

    # check if all inputs does have a name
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

  def find_audio_files(self) -> any:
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
          if "type" in file and "audio" in file["type"]:
            results.append(file)
            foundOnes = True

      if foundOnes == True:
        break

      # no valid file in outputs, look into inputs
      for j in range(0, len(inputs)):
        self.logger.verbose(f"check input chain[{i}]{j}")
        file = inputs[j]
        if "type" in file and "audio" in file["type"]:
          results.append(file)
          foundOnes = True

      if foundOnes == True:
        break

    return results

  def run(self):
    progress = 0
    results = []
    audiofiles = self.find_audio_files()

    if len(audiofiles) == 0:
      output_status_event("failed", 0, "Can't find audio files.")
      return

    overallprogress = 0

    self.logger.verbose(f"FOUND {len(audiofiles)} !!!")

    for k in range(0, len(audiofiles)):
      overallprogress = round(k / len(audiofiles) * 100)
      file = audiofiles[k]
      filename = file["name"]
      audio_file = file["path"]
      progress = 0
      language = ""
      temperature = self.options["asr"]["temperature"]
      temperatures = self.options["asr"]["temperatures"]

      if self.CONFIG["threads"] > 0:
        torch.set_num_threads(self.CONFIG["threads"])

      if (increment := self.options["asr"]["temperature_increment_on_fallback"]) is not None:
        temperatures = tuple(np.arange(temperature, 1.0 + 1e-6, increment))
      else:
        temperatures = [temperature]

      self.options["asr"]["temperatures"] = temperatures

      output_status_event("processing",
                          round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                          "Load model...")
      asr_options = remove_key(self.options["asr"], "chunk_size")
      asr_options = remove_key(asr_options, "temperature")
      asr_options = remove_key(asr_options, "temperature_increment_on_fallback")
      # 1. Transcribe with original whisper (batched)
      model = load_model(self.options["model"], self.CONFIG["device"],
                                  device_index=self.CONFIG["device_index"],
                                  compute_type=self.CONFIG["compute_type"],
                                  asr_options=asr_options,
                                  language=self.options["language"],
                                  vad_model=None,  # ignore
                                  vad_options=self.options["vad"],
                                  model=None,  # ignore,
                                  local_files_only=self.CONFIG["model_cache_only"],
                                  task=self.options["task"],
                                  download_root=self.CONFIG["model_dir"],
                                  threads=self.CONFIG["threads"],use_auth_token=self.CONFIG["hf_token"], )

      def progress_callback(p, curr_progress, overallprogress, audiofiles, k, title, max):
        output_status_event("processing",
                                     round(overallprogress + (((progress + (p/100*max)) / 100) * (k + 1 / len(audiofiles) * 100))),
                                     title)

      progress = 5
      output_status_event("processing",
                          round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                          f"Load audio file {filename}...")

      audio = load_audio(audio_file)
      progress = 10
      output_status_event("processing",
                          round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                          "Transcribe...")

      result = model.transcribe(audio, progress_callback=lambda p: progress_callback(p, progress, overallprogress, audiofiles, k, "Transcribing", 23), batch_size=self.CONFIG["batch_size"],
                                num_workers=0,  # ignore
                                language=self.options["language"],
                                task=None,  # ignore
                                chunk_size=self.options["asr"]["chunk_size"],
                                print_progress=False,
                                combined_progress=False,
                                verbose=self.CONFIG["verbose"]
                                )
      language = result["language"]
      progress = 33

      # delete model if low on GPU resources
      gc.collect()
      del model
      torch.cuda.empty_cache()

      if self.options["alignment"]["enabled"] == True:
        # 2. Align whisper output
        output_status_event("processing",
                            round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                            "Start alignment...")

        model_a, metadata = load_align_model(
          language_code=language, device=self.CONFIG["device"], model_dir=self.CONFIG["model_dir"], model_cache_only=self.CONFIG["model_cache_only"])
        result = align(result["segments"], model_a, metadata, audio, self.CONFIG["device"],
                                progress_callback=lambda p: progress_callback(p, progress, overallprogress, audiofiles, k, "Alignment", 33),
                                interpolate_method=self.options["alignment"]["interpolate_method"],
                                return_char_alignments=self.options["alignment"]["return_char_alignments"],
                                print_progress=False,
                                combined_progress=False)

        # delete model if low on GPU resources
        gc.collect()
        del model_a
        torch.cuda.empty_cache()

        progress = 66
        output_status_event("processing",
                            round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                            "Finished alignment.")

      if self.options["diarization"]["enabled"] == True:
        print("a")
        # 3. Assign speaker labels
        output_status_event("processing",
                            round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                            "Start diarization...")

        diarize_model = DiarizationPipeline(device=self.CONFIG["device"], token=self.CONFIG["hf_token"], cache_dir=self.CONFIG["model_dir"])

        progress = 70
        output_status_event("processing",
                            round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                            "Start diarization...")

        diarize_segments = diarize_model(audio, min_speakers=self.options["diarization"]["min_speakers"],
                                         max_speakers=self.options["diarization"]["max_speakers"],
                                         num_speakers=self.options["diarization"]["num_speakers"],
                                         progress_callback=lambda p: progress_callback(p, progress, overallprogress, audiofiles, k, "Diarization", 25))

        result = assign_word_speakers(diarize_segments, result)
        progress = 95
        output_status_event("processing",
                            round(overallprogress + ((progress / 100) * (k + 1 / len(audiofiles) * 100))),
                            "Prepare results...")

      # fix because diarization sets language to None
      result["language"] = language

      file_name = os.path.splitext(file["name"])[0]
      audio_name = os.path.splitext(os.path.basename(audio_file))[0]

      if len(result["segments"]) > 0:
        for format in self.options["export"]["output_format"]:
          writer = get_writer(format, self.temp_dir)
          writer(result, audio_file, {
            "max_line_width": None,
            "highlight_words": None,
            "max_line_count": None
          })
          mimetype = ""
          if format in ["txt", "srt"]:
            mimetype = "text/plain"
          elif format == "vtt":
            mimetype = "text/vtt"
          elif format == "json":
            mimetype = "application/json"
          elif format == "aud":
            mimetype = "application/octet-stream"

          new_file_name = file_name + "." + format
          results.append({
             "name": new_file_name,
             "type": mimetype,
             "path": f"{self.temp_dir}/{audio_name}.{format}"
          })

    gc.collect()

    output_status_event("success", 100, "Finished", results)
