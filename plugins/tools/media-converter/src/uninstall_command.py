from lib.command import Command

class UninstallCommand(Command):

  def __init__(self, config, args) -> None:
      super().__init__(config, args)

  def uninstall(self, args):
    # do tasks on uninstallation. The OCB calls this command before removing the tool folder. Don't remove the tool folder here.
    return
