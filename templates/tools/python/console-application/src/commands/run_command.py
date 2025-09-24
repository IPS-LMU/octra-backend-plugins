from ..functions import remove_key, output_status_event
from jsonmerge import merge
from .command import Command
import sys

class RunCommand(Command):
  inputs = []
  outputs = []
  task: any
  options: any

  default_options = {
    "$schema": "./preferences.schema.json",
    "version": "1.0.0",
    "conversion": {
      "output": {
        "targetFormat": "wav"
      }
    }
  }

  def __init__(self, config, options, inputs, outputs, task) -> None:
    super().__init__(config)

    self.options = remove_key(options, "$schema")
    self.options = remove_key(options, "version")
    self.inputs = inputs
    self.outputs = outputs
    self.task = task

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
    # example validation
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

    if error:
      sys.exit(1)

  def run(self):
    progress = 100
    results = []

    # do something

    progress = 100
    output_status_event("success", progress, f"Finished!", results)
