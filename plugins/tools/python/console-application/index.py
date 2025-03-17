from multiprocessing import Process
import argparse
import os
import yaml
import json
from src.commands.run_command import RunCommand
from src.commands.install_command import InstallCommand
from src.commands.update_command import UpdateCommand
from src.commands.uninstall_command import UninstallCommand
import os
import pathlib

process = Process()
# set the name
process.name = 'ocb_<plugin_name>'
os.chdir(pathlib.Path(__file__).parent.resolve())

# --------------------------------------------------------------
# Global default configuration
CONFIG = {}

# load info from index.conf.json
indexConfig = None
with open('index.conf.json') as f:
  indexConfig = json.load(f)

if os.path.isfile("config.yaml"):
  CONFIG = yaml.safe_load(open("config.yaml"))

parser = argparse.ArgumentParser(prog="console-application", description="Some description")
parser.add_argument('--version', action='version', version=indexConfig['version'])
subparsers = parser.add_subparsers(title="commands", description="Commands that the console application can run.")

# INSTALL
parser_install = subparsers.add_parser("install", help="The OCB runs this command on installation.",
                                       description="The OCB runs this command on installation.")
parser_install.add_argument("--destination_path",
                            help="Path to a tool folder the current version should be migrated to.", required=True)
parser_install.set_defaults(command="install")

# RUN
parser_run = subparsers.add_parser("run", prog="run",
                                   help="The bot runs this tool with given parameters as described in the specification.",
                                   description="The bot runs this tool with given parameters as described in the specification.")
parser_run.add_argument(
  "--task", help="ID of the current task", type=str, required=True)
parser_run.add_argument(
  "--options", help="JSON object containing options", type=str, required=True)
parser_run.add_argument(
  "--inputs", help="JSON array with file inputs", type=str, required=True)
parser_run.add_argument(
  "--outputs", help="JSON array with file outputs", type=str, required=True)
parser_run.add_argument(
  "--temp_dir", help="Path to a temp folder to save output files", type=str, required=True)
parser_run.set_defaults(command="run")

# UPDATE
parser_update = subparsers.add_parser("update", help="The OCB runs this command on update.",
                                      description="The OCB runs this command on update.")
parser_update.add_argument(
  "--destination_path", help="Path to a folder of the same tool with a previous version.", type=str, required=True)
parser_update.set_defaults(command="update")

# UNINSTALL
parser_uninstall = subparsers.add_parser("uninstall", help="The OCB runs this command on uninstall.",
                                         description="The OCB runs this command on uninstall.")
parser_uninstall.set_defaults(command="uninstall")

args = parser.parse_args()

try:
  if args.version:
    print(indexConfig.version)

  if args.command == "install":
    InstallCommand(CONFIG).install()
  elif args.command == "update":
    UpdateCommand(CONFIG).update(args.destination_path)
  elif args.command == "run":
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
