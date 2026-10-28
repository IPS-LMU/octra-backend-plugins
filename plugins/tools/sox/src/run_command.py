from jsonmerge import merge
import sys
import os
import subprocess
import mimetypes
from lib.functions import remove_key, output_status_event
from lib.command import Command
from lib.logger import Logger

class RunCommand(Command):
  inputs = []
  outputs = []
  task: any
  options: any
  CONFIG: any
  logger: Logger

  default_options = {
    "$schema": "./preferences.schema.json",
    "version": "1.0.0",
    "conversion": {
        "output" : {
          "targetFormat": "wav",
          "bitsPerSample": 16
        }
    }
  }

  def __init__(self, config, options, inputs, outputs, task, verbose) -> None:
    super().__init__(config)

    self.options = remove_key(options, "$schema")
    self.options = remove_key(options, "version")
    self.inputs = inputs
    self.outputs = outputs
    self.task = task
    os.makedirs(self.CONFIG["temp_dir"], exist_ok=True)
    self.logger = Logger({
      "verbose": verbose,
      "format": "json"
    })

    self.inputs.sort(key=lambda input: input["chain_index"], reverse=True)
    self.outputs.sort(key=lambda input: input["chain_index"], reverse=True)

    schema = {
        "properties": {
            "conversion": {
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
    audio_files = self.find_audio_files()

    if len(audio_files) == 0:
        output_status_event("failed", 0, "Can't find audio files.")

    for i in range(0, len(audio_files)):
        file = audio_files[i]
        temp_dir = self.CONFIG["temp_dir"]

        output_status_event("processing", progress, "Prepare ...")

        fullname = file["name"]
        file_name = os.path.splitext(fullname)[0]
        extension = self.options["conversion"]["output"]["targetFormat"]
        newFullname = f"{file_name}.{extension}"
        filePath = file["path"]

        progress = round(i/len(self.inputs) * 100)
        output_status_event("processing", progress, f"Convert file '{fullname}' to '{newFullname}'...")
        calls = [
        "sox"
        ]

        if "input" in self.options["conversion"]:
          inputOptions = self.options["conversion"]["input"]

        calls.append(filePath)

        if "output" in self.options["conversion"]:
          outputOptions = self.options["conversion"]["output"]

          if "sampleRate" in outputOptions:
              sampleRate = outputOptions["sampleRate"]
              calls.append("-r")
              calls.append(str(sampleRate))

          if "channels" in outputOptions:
              channels = outputOptions["channels"]
              calls.append("-c")
              calls.append(str(channels))

          if "bitsPerSample" in outputOptions:
              bitsPerSample = outputOptions["bitsPerSample"]
              calls.append("-b")
              calls.append(str(bitsPerSample))

          calls.append(f"{temp_dir}/{newFullname}")

        if "effects" in self.options["conversion"] and "remix" in self.options["conversion"]["effects"]:
            extractChannels = self.options["conversion"]["effects"]["remix"]
            extractChannels = list(map(str, extractChannels))
            calls.append("remix")
            calls = calls + extractChannels

        output_status_event("processing", progress, f"Run script {' '.join(calls)}", results)
        subprocess.call(calls)

        results.append({
        "name": newFullname,
        "type": mimetypes.guess_type(newFullname)[0],
        "path": os.path.abspath(f"{temp_dir}/{newFullname}")
        })

    progress = 100
    output_status_event("success", progress, f"Finished!", results)
