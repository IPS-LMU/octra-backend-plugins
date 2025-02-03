import sys
from jsonmerge import merge
import json


class Wrapper:
  inputs = []
  outputs = []
  task: any
  options: any
  CONFIG: any

  default_options = {
    "$schema": "./preferences.schema.json",
    "version": "1.0.0",
    "conversion": {
      "output": {
        "targetFormat": "wav"
      }
    }
  }

  def __init__(self, CONFIG, options, inputs, outputs, task) -> None:
    self.options = self.removekey(options, "$schema")
    self.options = self.removekey(options, "version")
    self.inputs = inputs
    self.outputs = outputs
    self.task = task

    self.CONFIG = CONFIG

    schema = {
      "properties": {
        "conversion": {
          "mergeStrategy": "append"
        }
      }
    }

    self.options = merge(self.default_options, self.options)

    self.validateInputs()

  # use this function to validate inputs
  def validateInputs(self):
    # example validation
    error = False

    if self.inputs == None or len(self.inputs) == 0:
      self.outputStatusEvent("failed", 0, "Empty inputs.")
      error = True

    # check if all inputs does have a name
    for i in range(0, len(self.inputs)):
      file = self.inputs[i]
      if "name" not in file:
        self.outputStatusEvent("failed", 0, "Each input file must have a name.")
        error = True
        break

    if len(self.findAudioFile()) == 0:
      self.outputStatusEvent("failed", 0, "Missing audio file.")
      error = True

    if error:
      sys.exit(1)

  def removekey(self, d, key):
    r = dict(d)
    if key in r.keys():
      del r[key]
    return r

  def outputEvent(self, event_name, body, message=None):
    print(json.dumps({
      "type": event_name,
      "message": message,
      "body": body
    }, ensure_ascii=False))
    sys.stdout.flush()

  # outputs a status event containing progress
  def outputStatusEvent(self, status, progress, message=None, results=None):
    body = {
      "status": status,
      "message": message,
      "progress": progress
    }

    if results is not None:
      body["results"] = results

    self.outputEvent("status", body, message)

  def run(self):
    progress = 100
    results = []

    # do something

    progress = 100
    self.outputStatusEvent("success", progress, f"Finished!", results)
