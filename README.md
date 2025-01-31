![OCB_Github_Logo.png](img/OCB_Github_Logo.png)

# ~ WIP ~ 

# Octra-Backend Plugins

This repository offers starter packages for developing plugins for the octra-backend.

## Background

The Octra-Backend (OCB) supports extensions, so called `plugins`. Plugins are packages that can be installed on the octra-backend and extends its features. Put simply, plugins are folders with a predefined structure containing configuration files and the application the OCB should extend with.

## Folder structure

For each plugin type there is a subfolder in `plugins` folder, e.g. `plugins/tools` for plugins of type tools. For each coding language there is another folder, e.g. `plugins/tools/python` for plugins written in Python. For now there is only one supported type of plugins: `tools`. The OCB associates tasks with tools, applications a task is going to be run with. Manual applications are going to be run by the user while automatic applications (e.g. ASR, file conversion) are going to be run by a bot - a digital robot - automatically.

## Workflows

- tools: A user creates a tool configuration for a given tool and associates this configuration to given tasks. Related to the processing type of the tool (manual/automatic) the task is going to be processed by a human or a digital robot (Bot). The tool receives the tool configuration, a list of inputs (file objects with URL or absolute paths) and processes these inputs. The results are saved using the OCTRA-API or returns a list of outputs (for command line applications run by a bot). 

## Development

Clone or download this repository and copy the template folder fitting your preferred coding language to your own codebase. You can find more information in the README.md file found in the copied folder.

## Specification
~ WIP ~ What devs have to consider, what are the limitations, structure of inputs/outputs configs etc.

