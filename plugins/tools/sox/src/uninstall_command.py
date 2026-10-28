from lib.command import Command

class UninstallCommand(Command):

  def __init__(self, config) -> None:
      super().__init__(config)

  def uninstall(self, args):
    # do tasks on uninstallation. The OCB calls this command before removing the tool folder. Don't remove the tool folder here.
    return
