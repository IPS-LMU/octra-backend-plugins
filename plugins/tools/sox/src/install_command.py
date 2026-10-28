from lib.command import Command
from shutil import which

class InstallCommand(Command):

  def __init__(self, config) -> None:
      super().__init__(config)

  def install(self, args):
    # do tasks on installation. The tools folder with its content was already placed in plugins/tools.

    if which("sox") is None:
      self.logger.error("Missing sox. Please install sox and re-run tool installation.")
      exit(1)

    return
