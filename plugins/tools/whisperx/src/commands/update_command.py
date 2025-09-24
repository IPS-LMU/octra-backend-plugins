from .command import Command

class UpdateCommand(Command):

  def __init__(self, config) -> None:
      super().__init__(config)

  def update(self, destination_path):
    # do tasks on update. "destination_path" as a absolute path to the tool folder with an older version the current tool folder should be upgraded to.
    # You should do the following tasks here:
    # 1. Compare the version of the previous tool with the current tool
    # 2. Run the migrations relative to the version difference
    # 3. Use output_status_event to return progress, success or error messages
    # 4. If an error occurs make sure to revert the changes (if possible). E.g. you can backup files from the previous version to a folder in the current folder before changes.
    # 5. On success make sure clean up all temporary files or backups

    return
