import glob
import itertools
import os
import shutil
import tempfile

from lib.functions import read_json_file
from lib.migration import Migration
from lib.functions import try_remove, try_copy, normalize_path


class StaticFilesMigration(Migration):
  version=''
  temp_path=''

  def __init__(self):
    super().__init__()
    pass

  def up(self, destination_folder, web_folder):
    previous_index_config_path = os.path.join(destination_folder, "index.conf.json")
    previous_index_config = read_json_file(previous_index_config_path)
    new_index_config = read_json_file(os.path.join(os.getcwd(), "index.conf.json"))

    if new_index_config is None:
      path = os.path.join(os.getcwd(), 'index.conf.json')
      raise Exception(f'`Missing index.conf.json: {path}`')

    self.replace_static_files(destination_folder)
    self.replace_source_files(destination_folder, previous_index_config, new_index_config)

  def down(self, destination_folder, web_folder):
    # not implemented
    pass

  def create_temp_directory(self):
    prefix = f'example-tool-{self.version}'
    self.temp_path = tempfile.mkdtemp(prefix=f'ocb-tool-{prefix}-')
    print(f'---> Created temp path in ${self.temp_path}...')

  def remove_temp_directory(self):
    os.rmdir(self.temp_path)

  def replace_static_files(self, destination_path):
    files_to_replace = [
      '.gitignore',
      'io-validation.json',
      'index.conf.schema.json',
      'LICENSE.md',
      'package-lock.json',
      'package.json',
      'preferences.defaults.json',
      'preferences.schema.json',
      'config_sample.yaml',
      'README.md',
      'CHANGELOG.md',
      'pyproject.toml',
      'uv.lock'
    ]

    cwd = os.getcwd()

    for file_to_replace in files_to_replace:
      source = os.path.join(cwd, file_to_replace)
      destination = os.path.join(destination_path, file_to_replace)

      if os.path.isfile(source):
        print(f'---> replace ${source}\n\t\t-> {destination}')
        try_remove(destination)
        shutil.copy(source, destination)

  def replace_source_files(self, destination_folder, previous_index_config, new_index_config):
    # remove old source files first
    cwd = os.getcwd()
    os.chdir(destination_folder)
    if "sourceFiles" in previous_index_config and "includes" in previous_index_config["sourceFiles"]:
      arr = list(map(lambda a: glob.glob(a, recursive= True), previous_index_config["sourceFiles"]["includes"]))
      files = set(itertools.chain.from_iterable(arr))
      if "excludes" in previous_index_config["sourceFiles"] and previous_index_config["sourceFiles"]["excludes"]:
        arr = list(map(lambda a: glob.glob(a, recursive= True), previous_index_config["sourceFiles"]["excludes"]))
        arr = itertools.chain.from_iterable(arr)
        files = set(map(lambda a:normalize_path(a), list(files - set(itertools.chain.from_iterable(arr)))))

      os.chdir(cwd)
      files = set(map(lambda a: os.path.join(destination_folder, a), files))
      for file in files:
        print(f'---> Remove file: {file}')
        try_remove(file)

    if "sourceFiles" in new_index_config and "includes" in new_index_config["sourceFiles"] and new_index_config["sourceFiles"]["includes"]:
      arr2 = list(map(lambda a: glob.glob(a, recursive= True), new_index_config["sourceFiles"]["includes"]))
      files = set(map(lambda a: normalize_path(a), itertools.chain.from_iterable(arr2)))
      if "excludes" in new_index_config["sourceFiles"] and new_index_config["sourceFiles"]["excludes"]:
        arr2 = list(map(lambda a: glob.glob(a, recursive= True), new_index_config["sourceFiles"]["excludes"]))
        files = files - set(map(lambda a: normalize_path(a), itertools.chain.from_iterable(arr2)))

      for file in files:
        destination = os.path.join(f'{destination_folder}', file)
        source = os.path.join(os.getcwd(), file)
        print(f'---> Copy file: {source} to {destination}')
        try_copy(source, destination)
