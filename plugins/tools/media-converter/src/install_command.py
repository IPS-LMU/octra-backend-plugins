from lib.command import Command
from shutil import which

class InstallCommand(Command):

  def __init__(self, config, args) -> None:
      super().__init__(config, args)

  def install(self, args):
    # do tasks on installation. The tools folder with its content was already placed in plugins/tools.

    if which("ffmpeg") is None:
      self.logger.error("Missing ffmpeg. Please install ffmpeg and re-run tool installation.")
      exit(1)

    return
