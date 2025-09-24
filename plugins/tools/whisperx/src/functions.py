import sys
import json

def remove_key(d, key):
  r = dict(d)
  if key in r.keys():
    del r[key]
  return r

def output_event(event_name, body, message=None):
  print(json.dumps({
    "type": event_name,
    "message": message,
    "body": body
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
