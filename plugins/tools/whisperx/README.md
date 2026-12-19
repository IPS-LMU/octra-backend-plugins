# WhisperX

## Installation

1. Copy this folder to the `plugins/tools` path of your OCB installation.
2. Rename the config_sample.yaml file to config.yaml.
3. Set the configuration options due your needs. Make sure each path is defined.
4. Make sure the "hf_token" is defined in config.yaml. It's the API token to your https://huggingface.co/ account.
5Login to the octra-web-backend as administrator, go to `tools` and hit the `install` button on the `whisperx`entry. The installation should be done automatically.

Notice about models: The models are going to be downloaded from the internet as soon as needed. If you are planing to use the OCB offline make sure to run tasks with the needed models before going offline.

## Update

1. Unzip the new tool version to any destination.
2. In terminal go to that directory and call `pip install -r requirements.txt`.
3. Call `python <new_version_directory>/index.py update --destination_path "<old_version_directory>"`

Running this adapts the old config files if necessary and overwrites old source files with new ones.

## Uninstall

In Octra-Web Backend go to tools section and click on remove. This will call the `uninstall` command for the tool, removes the tool from DB and file system.
