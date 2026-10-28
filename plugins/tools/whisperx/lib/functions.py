import sys
import json
import os
import shutil
import re
from functools import cmp_to_key
import time

def remove_key(d, key):
  r = dict(d)
  if key in r.keys():
    del r[key]
  return r

def output_event(event_name, body, message=None):
  print(json.dumps({
    "type": event_name,
    "message": message,
    "body": body,
    "timestamp": time.time() * 1000
  }, ensure_ascii=False))
  sys.stdout.flush()


# outputs a status event containing progress
def output_status_event(status, progress, message=None, results=None):
  body = {
    "status": status,
    "message": message,
    "progress": progress
  }

  if results is not None:
    body["results"] = results

  output_event("status", body, message)

def read_json_file(path):
  try:
    with open(path) as file:
      return json.load(file)
  except:
    return None

def find_index(search, condition):
  return next((i for i, value in enumerate(search) if condition(value)), -1)

def select_file(inputs, outputs, current_task_chain_index, func):
  def compare(a,b):
    if a["chain_index"] == b["chain_index"]:
      return 0

    if a["chain_index"] > b["chain_index"]:
      return -1
    else:
      return 1

  inputs.sort(key=cmp_to_key(compare))
  outputs.sort(key=cmp_to_key(compare))

  for i in reversed(range(0, current_task_chain_index)):
    filtered_inputs = list(filter(lambda a: a.chain_index == i, inputs))
    filtered_outputs = list(filter(lambda a: a.chain_index == i, outputs))

    if i < current_task_chain_index:
      # find in outputs only for previous tasks
      for filtered_output in filtered_outputs:
        if filter is not None and func(filtered_output) is not None:
          return filtered_output

    # check filteredIs
    for filtered_input in filtered_inputs:
      if filtered_input is not None and func(filtered_input) is not None:
        return filtered_input

    i -= 1

  return None

def find_audio_file_input(inputs, outputs, current_task_chain_index):
  return select_file(inputs, outputs, current_task_chain_index, lambda io: "audio" in io["type"])

def copy(source, destination):
  if os.path.isdir(source):
    shutil.copytree(source, destination)
  elif os.path.isfile(source):
    shutil.copy(source, destination)

def remove(path):
  if os.path.isdir(path):
    shutil.rmtree(path)
  elif os.path.isfile(path):
    os.unlink(path)

def try_copy(source, destination):
  try:
    copy(source, destination)
  except:
    # ignore
    pass

def try_remove(path):
  try:
    remove(path)
  except:
    # ignore
    pass

def normalize_path(path):
  return re.sub("((/)|(\\\\))+$", "", path)
