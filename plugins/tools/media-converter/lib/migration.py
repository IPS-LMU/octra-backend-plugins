import json
import os
import tempfile

from lib.functions import read_json_file

#
# A migration should do the following:
# 1. Backup data before doing changes in up();
# 2. Apply changes in up(). Throw errors on failure.
# 3. On failure down() is run by the caller if an error was thrown in up(). The down() method should revert all changes made in up()
#
class Migration:
  version=''
  temp_path=''

  def __init__(self):
    pass

  def up(self, destination_folder, web_folder):
    # not implemented
    pass

  def down(self, destination_folder, web_folder):
    # not implemented
    pass

  def create_temp_directory(self):
    prefix = f'example-tool-{self.version}'
    self.temp_path = tempfile.mkdtemp(prefix=f'ocb-tool-{prefix}-')
    print(f'---> Created temp path in ${self.temp_path}...')

  def remove_temp_directory(self):
    os.rmdir(self.temp_path)

  def clean_up(self):
    if self.temp_path is not None and self.temp_path != '' and os.path.isdir(self.temp_path) :
      print(f'`---> Remove temp folder ${self.temp_path} ...')
      os.rmdir(self.temp_path)
      print(f'---> Temp folder successfully removed.')

  def change_version_to_migration_version(self, previous_index_config_path):
    # change version in index.conf.json
    index_config_json = read_json_file(previous_index_config_path)

    if index_config_json is None:
      raise Exception("Can't parse index.conf.json file.")

    index_config_json.version = self.version
    with open(previous_index_config_path, "w") as f:
      f.write(json.dumps(index_config_json, ensure_ascii=False, indent=2))


