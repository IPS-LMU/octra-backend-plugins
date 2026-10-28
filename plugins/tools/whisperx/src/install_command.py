from lib.command import Command


class InstallCommand(Command):

  def __init__(self, config) -> None:
      super().__init__(config)

  def install(self, args):
    # do tasks on installation. The tools folder with its content was already placed in plugins/tools.
    return
