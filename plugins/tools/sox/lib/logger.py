import json
import sys
import time

class Logger:
  options = {
    "format": "shell",
    "verbose": False
  }

  def __init__(self, options) -> None:
    self.options = options

  def log(self, message) -> None:
    if self.options["format"] == "shell":
      print(message)
    else:
      print(json.dumps({
        "type": "info",
        "message": message,
        "timestamp": time.time() * 1000
      }, ensure_ascii=False))
      sys.stdout.flush()

  def warn(self, message) -> None:
    if self.options["format"] == "shell":
      print(message)
    else:
      print(json.dumps({
        "type": "warning",
        "message": message,
        "timestamp": time.time() * 1000
      }, ensure_ascii=False))
      sys.stdout.flush()

  def error(self, message) -> None:
    if self.options["format"] == "shell":
      print(message)
    else:
      print(json.dumps({
        "type": "error",
        "message": message,
        "timestamp": time.time() * 1000
      }, ensure_ascii=False))
      sys.stdout.flush()

  def verbose(self, message) -> None:
    if self.options["verbose"]:
      if self.options["format"] == "shell":
        print(message)
      else:
        print(json.dumps({
          "type": "verbose",
          "message": message,
          "timestamp": time.time() * 1000
        }, ensure_ascii=False))
        sys.stdout.flush()
