# WhisperX

## Installation

1. Make sure Python is installed.
2. Follow instructions from https://github.com/m-bain/whisperX . If you are going to use conda, change `cli` attribute in index.conf.json.
3. In terminal go to the tool directory and call `pip install -r requirements.txt`
4. In OCTRA web-backend go to tools section and install the tool.

## Update

1. Unzip the new tool version to any destination.
2. In terminal go to that directory and call `pip install -r requirements.txt`.
3. Call `python <new_version_directory>/index.py update --destination_path "<old_version_directory>"`

Running this adapts the old config files if necessary and overwrites old source files with new ones.

## Uninstall

In Octra-Web Backend go to tools section and click on remove. This will call the `uninstall` command for the tool, removes the tool from DB and file system.
