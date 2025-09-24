import json
import os.path

from lib.command import Command
from pathlib import Path
from os import path

from lib.functions import read_json_file, find_index
from src.migrations.static_files_migration import StaticFilesMigration


class UpdateCommand(Command):
  CONFIG:any
  migrations = []

  def __init__(self, config) -> None:
    super().__init__(config)
    self.CONFIG = config

  def update(self, args):
    destination_path = Path(args.destination_path).resolve()
    web_folder_path = None
    if "web_path" in args.__dict__.keys()  and args.web_path is not None:
      web_folder_path = Path(args.web_path).resolve()
    old_index_path = path.join(destination_path, "index.conf.json")

    if os.path.isfile(old_index_path):
      old_index_json = read_json_file(old_index_path)
      if old_index_json is None:
        print("Error reading index.conf.json file in destination folder.")
        exit(1)
      new_index_config_json = read_json_file(path.join(os.getcwd(), "index.conf.json"))
      if new_index_config_json is None:
        print("Error reading index.conf.json file in current folder.")
        exit(1)

      migrations_uo_to_latest = self.get_migrations_in_between(old_index_json["version"])
      migrations_in_between = list(filter(lambda a: a.version != new_index_config_json["version"], migrations_uo_to_latest))

      if old_index_json["version"] != new_index_config_json["version"]:
        print(f'-> Update tool from {old_index_json["version"]} to {new_index_config_json["version"]}', end=None)
        if len(migrations_in_between) > 0:
          concat_arr = ','.join(list(map(lambda a: a.version, migrations_in_between)))
          print(f' over {concat_arr}', end=None)
        print('')

        for migration in migrations_uo_to_latest:
          print(f'--> Run migration ${migration.version} ...')
          try:
            migration.up(destination_path, web_folder_path)
          except:
            print(f'`--> Error running migration {migration.version}')
            migration.down(destination_path, web_folder_path)
            print(f'--> Aborted migration.')
            exit(1)

        self.update_static_files(old_index_json, new_index_config_json, destination_path, old_index_path, web_folder_path)

      else:
        print('Nothing to do.')
        exit(0)

  def update_static_files(self, old_index_json, new_index_conf_json, destination_path, old_index_conf_path, web_folder_path):
    static_files_migration = StaticFilesMigration()

    print(f'\n--> Run static files migration ...')
    static_files_migration.up(destination_path, web_folder_path)

    # make sure the version is the same as the new one
    old_index_json = read_json_file(old_index_conf_path)
    old_index_json["version"] = new_index_conf_json["version"]
    with open(old_index_conf_path, "w") as f:
      json_dump = json.dumps(old_index_json, indent=2, ensure_ascii=False)
      f.write(json_dump)
    pass

  def get_migrations_in_between(self, current_version):
    migration_of_current_version_index = find_index(self.migrations, lambda a: a.version == current_version)

    if migration_of_current_version_index > -1:
      return self.migrations[migration_of_current_version_index + 1:]
    else:
      return self.migrations
