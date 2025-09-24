from multiprocessing import Process
import argparse
import os
import yaml
import json
from src.install_command import InstallCommand
from src.update_command import UpdateCommand
from src.uninstall_command import UninstallCommand
import os
import pathlib

process = Process()
# set the name
process.name = 'ocb_whisperx'
os.chdir(pathlib.Path(__file__).parent.resolve())

# --------------------------------------------------------------
# Global default configuration
CONFIG = {
    # the path to save model files; uses ~/.cache/whisper by default (default: None)
    "model_dir": "./model",
    # path to HF_HOME
    "hf_home": "./hf",
    # path to pyannote cache
    "pyannote_cache": "./pyannote",
    # path to torch home
    "torch_home": "./torch",
    "mpl_config_dir": "./mpl",
    # device to use for PyTorch inference (default: cpu)
    "device": "cpu",
    # device index to use for FasterWhisper inference (default: 0)
    "device_index": 0,
    "batch_size": 16,  # reduce if low on GPU mem
    # change to "int8" if low on GPU mem (may reduce accuracy)
    "compute_type": "float32",
    "threads": 0,
    "verbose": False,
    "hf_token": ""
}

# load info from index.conf.json
indexConfig = None
with open('index.conf.json') as f:
  indexConfig = json.load(f)

if os.path.isfile("config.yaml"):
  CONFIG = yaml.safe_load(open("config.yaml"))

os.environ["HF_HOME"] = CONFIG["hf_home"]
os.environ["TORCH_HOME"] = CONFIG["torch_home"]
os.environ["PYANNOTE_CACHE"] = CONFIG["pyannote_cache"]
os.environ["MPLCONFIGDIR"] = CONFIG["mpl_config_dir"]

parser = argparse.ArgumentParser(prog="console-application", description="Some description")
parser.add_argument('--version', action='version', version=indexConfig['version'])
subparsers = parser.add_subparsers(title="commands", description="Commands that the console application can run.")

# INSTALL
parser_install = subparsers.add_parser("install", help="The OCB runs this command on installation.",
                                       description="The OCB runs this command on installation.")
parser_install.add_argument("--api_url",
                            help="URL to the API", required=False)
parser_install.add_argument("--web_path",
                            help="Path to the folder for web apps. Only needed if serving web apps is enabled in the OCB.", required=False)
parser_install.add_argument("--app_token",
                            help="API token for this tool. Only available if needsAppToken in index.conf.json is set to true.", required=False)
parser_install.set_defaults(command="install")

# RUN
parser_run = subparsers.add_parser("run", prog="run",
                                   help="The bot runs this tool with given parameters as described in the specification.",
                                   description="The bot runs this tool with given parameters as described in the specification.")
parser_run.add_argument(
  "--task", help="JSON object containing the task id and the chain index", type=str, required=True)
parser_run.add_argument(
  "--options", help="JSON object containing options for a given tool configuration. The structure resembles the schema file you added to the tool folder", type=str, required=True)
parser_run.add_argument(
  "--inputs", help="JSON array of input files for the current task. See JSON Format", type=str, required=False)
parser_run.add_argument(
  "--outputs", help="SON array of output files for the current task. See JSON Format", type=str, required=False)
parser_run.add_argument(
  "--temp_dir", help="Absolute path to a temporary directory. If you need to generate files, you are allowed to save them here. The files are going to be moved later when the OCB retrieves the results.", type=str, required=True)
parser_run.add_argument(
  "--app_token", help="API token for this tool. Only available if needsAppToken in index.conf.json is set to true.", type=str, required=False)
parser_run.add_argument(
  "--api_url", help="URL to the API", type=str, required=False)
parser_run.set_defaults(command="run")

# UPDATE
parser_update = subparsers.add_parser("update", help="The OCB runs this command on update.",
                                      description="The OCB runs this command on update.")
parser_update.add_argument(
  "--destination_path", help="Destination of a target folder the version should be upgraded to.", type=str, required=True)
parser_update.add_argument(
  "--app_token", help="API token for this tool. Only available if needsAppToken in index.conf.json is set to true.", type=str, required=False)
parser_update.add_argument(
  "--api_url", help="URL to the API", type=str, required=False)
parser_update.set_defaults(command="update")

# UNINSTALL
parser_uninstall = subparsers.add_parser("uninstall", help="The OCB runs this command on uninstall.",
                                         description="The OCB runs this command on uninstall.")
parser_uninstall.set_defaults(command="uninstall")

args = parser.parse_args()


try:
  if "version" in args:
    print(indexConfig.version)
    exit(0)

  if args.command == "install":
    InstallCommand(CONFIG).install(args)
  elif args.command == "update":
    UpdateCommand(CONFIG).update(args)
  elif args.command == "run":
    # IMPORTANT: import WhisperWrapper AFTER setting env variables
    from src.run_command import RunCommand

    CONFIG["temp_dir"] = args.temp_dir
    options = json.loads(args.options)
    inputs = json.loads(args.inputs)
    outputs = json.loads(args.outputs)
    task = json.loads(args.task)
    RunCommand(CONFIG, options, inputs, outputs, task).run()
  elif args.command == "uninstall":
    UninstallCommand(CONFIG).uninstall()
except AttributeError:
  parser.print_help()
  parser.exit()

