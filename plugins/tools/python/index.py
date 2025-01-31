from multiprocessing import Process
import json
import argparse
from src.wrapper import Wrapper
import os
import yaml

process = Process()
# set the name
process.name = 'ocb_<plugin_name>'

# --------------------------------------------------------------
# SOX global configuration

CONFIG = {}

# something changed

if os.path.isfile("config.yaml"):
  CONFIG = yaml.safe_load(open("config.yaml"))

parser = argparse.ArgumentParser("connector")
parser.add_argument(
  "--task", help="ID of the current task", type=str, required=True)
parser.add_argument(
  "--options", help="JSON object containing options", type=str, required=True)
parser.add_argument(
  "--inputs", help="JSON array with file inputs", type=str, required=True)
parser.add_argument(
  "--outputs", help="JSON array with file outputs", type=str, required=False)
parser.add_argument(
  "--temp_dir", help="Path to a temp folder to save output files", type=str, required=True)
args = parser.parse_args()

CONFIG["temp_dir"] = args.temp_dir

SoxWrapper(CONFIG, json.loads(args.options), json.loads(args.inputs), json.loads(args.outputs),
           json.loads(args.task)).run()
