from multiprocessing import Process
import argparse
import os

import yaml
import json
from src.install_command import InstallCommand
from src.update_command import UpdateCommand
from src.uninstall_command import UninstallCommand
from lib.functions import output_status_event
import os
import pathlib
import sys
import nltk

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
    "hf_token": "",
    "nltk_data": "./nltk_data",
    "model_cache_only": False
}

# load info from index.conf.json
indexConfig = None
application_path = None
# determine if application is a script file or frozen exe
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
elif __file__:
    application_path = os.path.dirname(__file__)

with open(os.path.join(application_path, 'index.conf.json')) as f:
  indexConfig = json.load(f)

if os.path.isfile("config.yaml"):
  with open("config.yaml") as f:
    new_values = yaml.safe_load(f)

  CONFIG.update(new_values)

os.environ["HF_HOME"] = CONFIG["hf_home"]
os.environ["TORCH_HOME"] = CONFIG["torch_home"]
os.environ["PYANNOTE_CACHE"] = CONFIG["pyannote_cache"]
os.environ["MPLCONFIGDIR"] = CONFIG["mpl_config_dir"]

# Keep DLL directory handles alive for the lifetime of the process on Windows.
_WINDOWS_DLL_DIRECTORY_HANDLES = []
# torchcodec 0.7.x supports FFmpeg 4–7 shared libraries; prefer FFmpeg 7 (avcodec-61.dll)
# so a newer FFmpeg installation (e.g. FFmpeg 8/9) earlier in PATH does not take precedence.
_TORCHCODEC_COMPATIBLE_AVCODEC_DLLS = (
    "avcodec-61.dll",  # FFmpeg 7.x
    "avcodec-60.dll",  # FFmpeg 6.x
    "avcodec-59.dll",  # FFmpeg 5.x
    "avcodec-58.dll",  # FFmpeg 4.x
)


def register_windows_ffmpeg_dll_directory():
    if sys.platform != "win32" or not hasattr(os, "add_dll_directory"):
        return None

    candidates = []
    seen = set()

    def add_candidate(directory):
        if not directory:
            return
        cleaned = directory.strip().strip('"')
        if not cleaned:
            return
        normalized = os.path.normcase(os.path.normpath(cleaned))
        if normalized in seen or not os.path.isdir(cleaned):
            return
        seen.add(normalized)
        candidates.append(cleaned)

    add_candidate(CONFIG.get("ffmpeg_bin_dir"))
    add_candidate(os.environ.get("FFMPEG_BIN"))

    for entry in os.environ.get("PATH", "").split(os.pathsep):
        cleaned = entry.strip().strip('"')
        if not cleaned or not os.path.isdir(cleaned):
            continue
        add_candidate(cleaned)
        # Also resolve symlinked ffmpeg.exe (e.g. WinGet\Links -> package bin directory)
        ffmpeg_exe = os.path.join(cleaned, "ffmpeg.exe")
        if os.path.isfile(ffmpeg_exe):
            try:
                add_candidate(os.path.dirname(os.path.realpath(ffmpeg_exe)))
            except OSError:
                pass

    for dll_name in _TORCHCODEC_COMPATIBLE_AVCODEC_DLLS:
        for directory in candidates:
            if os.path.isfile(os.path.join(directory, dll_name)):
                try:
                    handle = os.add_dll_directory(directory)
                    _WINDOWS_DLL_DIRECTORY_HANDLES.append(handle)
                    return directory
                except OSError:
                    continue

    return None


# Must run before importing whisperx / pyannote / torchcodec on Windows (Python 3.8+ ignores PATH for DLLs).
register_windows_ffmpeg_dll_directory()

# TODO move this to installation later
if not os.path.exists(CONFIG["nltk_data"]):
    os.makedirs(CONFIG["nltk_data"])

nltk.data.path.insert(0, CONFIG["nltk_data"])
try:
    nltk.data.find("tokenizers/punkt_tab")
except LookupError:
    nltk.download("punkt", download_dir=CONFIG["nltk_data"])
    nltk.download("punkt_tab", download_dir=CONFIG["nltk_data"])

parser = argparse.ArgumentParser(prog="ocb-whisperx-wrapper", description="Some description")
parser.add_argument('--version', action='version', version=indexConfig['version'])
subparsers = parser.add_subparsers(title="commands", description="Commands that the console application can run.")

# INSTALL
parser_install = subparsers.add_parser("install", help="The OCB runs this command on installation.",
                                       description="The OCB runs this command on installation.")
parser_install.add_argument("--api_url",
                            help="URL to the API", required=False)
parser_install.add_argument("--web_path",
                            help="Path to the folder for web apps. Only needed if serving web apps is enabled in the OCB.", required=False)
parser_install.add_argument("--outputFormat", help="Format of outputs to the console. Either 'shell' or 'json'", default="shell")
parser_install.add_argument("--verbose", action="store_true", help="Show outputs for debugging")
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
  "--api_url", help="URL to the API", type=str, required=False)
parser_run.add_argument("--verbose",
                            action="store_true",
                            help="Show outputs for debugging")
parser_run.set_defaults(command="run")

# UPDATE
parser_update = subparsers.add_parser("update", help="The OCB runs this command on update.",
                                      description="The OCB runs this command on update.")
parser_update.add_argument(
  "--destination_path", help="Destination of a target folder the version should be upgraded to.", type=str, required=True)
parser_update.add_argument(
  "--api_url", help="URL to the API", type=str, required=False)
parser_update.add_argument("--outputFormat",
                            help="Format of outputs to the console. Either 'shell' or 'json'", default="shell")
parser_update.add_argument("--verbose",
                            action="store_true",
                            help="Show outputs for debugging")
parser_update.set_defaults(command="update")
parser_update.add_argument("--web_path",
                            help="Path to the folder for web apps. Only needed if serving web apps is enabled in the OCB.", required=False)

# UNINSTALL
parser_uninstall = subparsers.add_parser("uninstall", help="The OCB runs this command on uninstall.",
                                         description="The OCB runs this command on uninstall.")
parser_uninstall.add_argument("--outputFormat",
                            help="Format of outputs to the console. Either 'shell' or 'json'", default="shell")
parser_uninstall.add_argument("--verbose",
                            action="store_true",
                            help="Show outputs for debugging")
parser_uninstall.set_defaults(command="uninstall")

args = parser.parse_args()


if not hasattr(args, 'command'):
  parser.print_help()
  parser.exit()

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
    try:
      options = json.loads(args.options)
      inputs = json.loads(args.inputs)
      outputs = json.loads(args.outputs)
      task = json.loads(args.task)
    except json.JSONDecodeError as e:
      parser.error(f"Invalid JSON in arguments: {e}")
    verbose = args.verbose
    RunCommand(CONFIG, options, inputs, outputs, task, verbose).run()
  elif args.command == "uninstall":
    UninstallCommand(CONFIG).uninstall(args)
except Exception as e:
  import traceback
  traceback.print_exc()
  sys.exit(1)
