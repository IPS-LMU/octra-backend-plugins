# media-cutter

MediaCutter slices a given audio file with a given transcript into pieces. It uses ffmpeg and sox under the hood.

## Installation

1. Make sure NodeJS and ffmpeg is installed:

```shell
node -v && sox --version && ffmpeg --help
```

2. In terminal go to the tool directory and call `npm install`
3. In OCTRA web-backend go to tools section and install the tool.

## Update

1. Unzip the new tool version to any destination.
2. In terminal go to that directory and call `npm install`.
3. Call `node <new_version_directory>/index.mjs update --destination_path "<old_version_directory>"`

Running this adapts the old config files if necessary and overwrites old source files with new ones.

## Uninstall

In Octra-Web Backend go to tools section and click on remove. This will call the `uninstall` command for the tool, removes the tool from DB and file system.
