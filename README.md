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

## Tool folder structure

In order to inject a plugin of type `tool` you need to create a folder named like your tool without special characters. The folder should have the following structure:

- &lt;tool_name&gt;
  - **index.conf.json**: Entry point of the package. It defines all important meta data and configuration for OCB to run the tool.
  - **io-validation.json**: The OCB validates IO (files) uploaded by a user in order to evaluate if they are compatible with a given tool. See [json-sets](https://www.npmjs.com/package/@octra/json-sets) package for more information.
  - **preferences.defaults.json** (optional): JSON file that contains default settings for the tool. (required)
  - **preferences.schema.json** (optional): JSON Schema file for validating the settings given by a user. It should contain descriptions for each offered option. (required)
  - **README.md**: File that describes the tool and important steps to take on install/update/uninstall.
  - **LICENSE.md** (optional): Text file with the license of the tool
  - **CHANGELOG.md** (optional): Text file containing changes for each version

More files can be appended to the folder related to the tool. E.g. if you have a console-application coded with Python, it makes sense to add files like `requirements.txt`, a config file for the application and the source code. See [python example](templates/tools/python/console-application).

## index.conf.json

The index.conf.json file is the most important file in a tool package. It defines all needed information to run a tool. For more information see the index.conf.schema.json file.

### Definition of assets needed on run time

In the index.conf.json you can add assets to the list of `supportedTaskTypes`. Additionally to the the JSON properties defined by [JSON sets](https://www.npmjs.com/package/@octra/json-sets) you can optionally add JSON set definition for assets in a additional property `neededAssets`. The only difference to a normal JSON set declaration are the additional properties for expressions:

- **defaultName:** Dafault name for this asset.
- **defaultFile:** Relative path to the default file for this asset.
- **schemaFile:** relative Path to the schema file for this asset.
- **mimeType:** MIME type of the asset.

#### Example for neededAssets:

Octra needs at least one guidelines JSON file and one functions.js file:

```text
...
"neededAssets": [
  {
    "combine": {
      "type": "and",
      "expressions": [
        {
          "name": "guidelines",
          "select": ">= 1",
          "with": [
            {
              "extension": [
                ".json"
              ],
              "defaultName": "guidelines_en",
              "defaultFile": "assets/task_types/guidelines.json",
              "schemaFile": "assets/task_types/guidelines.schema.json",
              "mimeType": [
                "application/json"
              ]
            }
          ]
        },
        {
          "name": "functions",
          "select": "1",
          "with": [
            {
              "extension": [
                ".js"
              ],
              "defaultName": "functions",
              "defaultFile": "assets/task_types/functions.js",
              "mimeType": [
                "application/javascript"
              ]
            }
          ]
        }
      ]
    }
  }
]
```

## preferences.schema.json

The preferences.schema.json file is important for validation of the settings made by a user. You define here 1.) how the JSON object for settings looks like, 2.) The valid attributes and types and 3.) The description and titles of the options for GUI generation.

> [!IMPORTANT]
> If your tool supports more than one task type (defined in index.conf.json) you need to create following files for each task type: `preferences.schama.json`, `preferences.defaults.json`, `io-validation.json`.

### Required attributes

- `"$id"`: Version of the preferences.schema.json file
- `"$gui_support"`: Defines if the web-backend should generate a GUI for the settings. If you can't ensure compatibility with the GUI generator, make sure to set it to `false`.
- `"type"`: `"object"`
- `"required"`: `["version", "$schema"]`

## preferences.json

This file contains the default settings for your tool. Whenever a user creates a new tool configuration associated with your tool and a specific task type this file is going to be used.
See chapter [Required attributes](#required-attributes) for attributes you have to implement.

## io-validation.json

A file that defines a valid set of IO (files) with given attributes for your tool. The file is used for validation before files are uploaded to the server. For more information see the package [json-sets](https://www.npmjs.com/package/@octra/json-sets).

## Tool implementation

There are two options for communication between the OCB and a tool:

1. Using the REST API. The tool asks for data from the web server. This option can be used to remotely communicate with the OCB. It can be used e.g. for web applications, mobile apps, desktop apps. Users can authenticate with the OCB and run tasks or the app itself authenticates and run tasks automatically.
2. Running console applications (cli) on the server machine. The OCB runs the tool automatically with given parameters. A bot is going to search for tasks that are associated to your tool.

In both cases the OCB decides which task needs to be run next. If your tool is run automatically it just needs to process the data it receives and return the results. For REST-API see the [API reference](https://clarin.phonetik.uni-muenchen.de/webapps/octra-api/reference).

### CLI needed for tools

A CLI (command line interface) is mandatory for automatic and manual tools. You find templates for some coding languages in this repository in `templates/tools/<coding-language>/console-application`. Examples can be found in `plugins/tools` directory. For OCB installation it's mandatory to have NodeJS and Python installed. The OCB offers to download and install NodeJS and Python as well as uv locally.

### Requirements

1. The console application must support the following commands (for details see commands section):

- install: The OCB calls this command on installation.
- run: The bot calls this command with supported arguments.
- update: The OCB calls this command on update.
- uninstall: The OCB calls this command on uninstallation.

2. The console application must support the following general arguments:

- --version: outputs the current version to the console (semantic versioning, e.g. "1.0.0")
- --help: Outputs an overview about supported commands.
- --outputFormat: Outputs an overview about supported commands.

The CLI for your tool may support additional commands and parameters.

### outputFormat

As described before console applications must provide a `--outputFormat` argument that defines which format is going to be used to output messages on the console. For now, two types must be supported:

- "shell": Normal output to the console.
- "json": Output message to stringified JSON. Important to parse messages.

It's recommended to implement a Logger for your console application that defines the format globally.

#### outputFormat JSON

The OCB parses messages so it's important to output messages to a fixed JSON format. Here is the JSON schema:

````JSON
{
  "type": "object",
  "required": ["type", "timestamp"],
  "properties": {
    "type": {
      "type": "string",
      "description": "Protected types: 'info', 'warning', 'error', 'verbose', 'success'."
    },
    "message": {
      "type": "message",
      "description": "Text of the message."
    },
    "timestamp": {
      "type": "number",
      "description": "Unix timestamp in miliseconds in UTC."
    },
    "body": {
      "type": "object",
      "description": "Context of the message. E.g. for events."
    }
  }
}
````

If you want to report progress of the current process while your console application ist running, see chapter `Status messages`.

### Commands

#### install

This command is called by the OCB on installation. At the time of installation the tool folder is already placed to the tools directory. Calling this command only affects custom changes e.g. installing the web-application to the web apps directory.

##### Parameters

- web_path (optional): Path to the web apps folder. This parameter only exists if serving web applications is enabled.
- api_url (optional): URL to the API. Only relevant for tools that use the REST API.
- verbose: Output additional information if this argument is set

##### Environment Variables:

- OCB_APP_TOKEN (optional): If needsAppToken in index.conf.json is true, this environment variable is set. Only relevant for tools that use the REST API.

#### run

This command is called when a bot from the OCB runs a task using this tool.

##### Parameters:

- task: JSON object containing the task id and the chain index:

```json
{
  "id": "string",
  "chain_index": "number"
}
```

- task.id: ID of the task the current tool is applied to.
- task.chain_index: The index of the current task in a task chain defined by `use_outputs_from_task`. `chain_index` = 0 means task is the first of a chain, `chain_index` = 1 means second a.s.o. For more information about `chain_index` go to chapter [Logic about chain indices](#logic-about-chain-indices)
- options: JSON object containing options for a given tool configuration. The structure resembles the schema file you added to the tool folder.
- inputs: JSON array of input files for the current task. See [JSON Format](#json-format-for-inputs-and-outputs).
- outputs: JSON array of output files for the current task (optional). Outputs are only available if it's a re-rerun or files where associated as outputs to the task manually. See [JSON Format](#json-format-for-inputs-and-outputs).
- temp_dir: absolute path to a temporary directory. If you need to generate files, you are allowed to save them here. The files are going to be moved later when the OCB retrieves the results.
- api_url (optional): If needsAppToken in index.conf.json is true, this parameter is set. URL to the API. Only relevant for tools that use the REST API.
- verbose: Output additional information if this argument is set

##### Environment Variables:

- OCB_APP_TOKEN (optional): If needsAppToken in index.conf.json is true, this environment variable is set. Only relevant for tools that use the REST API.


##### Guidelines

1. Make sure your tool outputs status messages:

- Output status messages as JSON string without newlines. See [status messages](#status-messages).

3. Your tool must output the list of results as JSON array:

- See [JSON Format for inputs and outputs](#json-format-for-inputs-and-outputs)

> [!IMPORTANT]
> It's recommended to save long outputs to the filesystem and provide absolute paths to the "results" array instead of using the "content" attribute. You are allowed to save files to the temporary directory.

### update

On update the OCB runs the console application of the new tool package for your tool and applies the changes on the old tool package. There are no update packages, only installation packages containing all files needed for a clean installation. On update the script should apply the changes in migrations and overwrite all old files with the new ones.

##### Parameters:

- destination_path: Path to the old tool folder.
- web_path (optional): Path to the web apps folder. This parameter only exists if serving web applications is enabled. A web tool can use this to update its web application.
- api_url (optional): URL to the API. Only relevant for tools that use the REST API.
- verbose: Output additional information if this argument is set

##### Environment Variables:

- OCB_APP_TOKEN (optional): If needsAppToken in index.conf.json is true, this environment variable is set. Only relevant for tools that use the REST API.
  
Example:

```
  cd <new_tool_package_folder> && python index.py --destination_path=<path>
```

In this example the `python index.py` is the command declared in index.conf.json in the property `command`.

#### Update routine

1. Read version x from index.conf.json (old version) with that one from the new package y.
2. Get all migrations needed to get from version x to y from the new tool package.
3. Run the migrations sequentially but not the last one. On success update to its new version and continue to the next one. On fail exit the script with a code > 0. See the chapter migration routine for more information.
4. On the last migration replace all old source files with the new ones before updating to the latest version.

#### Migration routine

A migration should do changes on files outside of the defined `sourceFiles` only. After the last migration all files and folders defined in sourceFiles should be replaced with that ones defined in the `sourceFiles` of the index.conf.json of the installation package.

> [!IMPORTANT]
Updating a web application (when serving web apps is enabled) and its manual in `<web_folder>` should be done as a migration.

1. Check if there are files outside of the defined `sourceFiles`to delete. Delete these files if existed.
2. Check for files to change. If these files don't exist in the old tool package, check if these exist in the new tool package. If yes, copy them before applying changes.
3. Check for files to add. If these files don't exist in the new tool package, output a warning and skip these.
4. After running the migrations Replace all source files defined in index.conf.json `sourceFiles`.
5. Update the version in index.conf.json to the version of the current migration.

### uninstall

Runs commands that are needed to uninstall the tool incl. removing the tool folder. A user or the OCB runs this command in the installed tool directory.

Example:

```
  cd plugins/tools/<tool_pkg> && python index.py uninstall
```

In this example the `python index.py` is the command declared in index.conf.json in the property `command`.

### help

Outputs a help text with a short overview about all supported commands.

Example:
```
Usage: media-cutter [options] [command]

Some description

Options:
  -V, --version     output the version number
  -h, --help        display help for command

Commands:
  install           The OCB runs this command on installation.
  run [options]     The OCB bot runs this command with given task data.
  update [options]  The OCB runs this command on update.
  uninstall         The OCB runs this command on uninstallation.
  help [command]    display help for command  
```

## JSON Format for inputs and outputs

```JSON
{
  "type": "object",
  "properties": {
    "chain_index": {
      "type": "number",
      "description": "Defines the relative position of the file in the task chain. 0 = this task, -1 = previous task a.s.o."
    },
    "task_id": {
      "type": "number",
      "description": "ID of the task referenced to this IO."
    },
    "name": {
      "type": "string",
      "description": "The file name."
    },
    "type": {
      "type": "string",
      "description": "The MIME type of the file."
    },
    "path": {
      "type": "string",
      "description": "The absolute path to the file. Only 'path' or 'content' may be given."
    },
    "content": {
      "type": "string",
      "description": "If it's a text file, the file can contain its text here. Only 'path' or 'content' may be given"
    }
  }
}
```

Either `content` or `path` must be set. For outputs (the results of the task your tool was working on) the `path` attribute must be an absolute path to a file located in the `temp_dir` folder.

> [!IMPORTANT]
> Text inputs are provided as file paths only.

## Logic about chain indices

The OCB calls the console application with the required parameters. The console application has to parse the parameters. The IO given by the parameters needs to be processed in a logical way by given chain_index.

#### Example:

If a tool for audio processing needs an audio file for a task and its `chain_index = 2`, but there is no input with `chain_index = 2` (= no input for current task) the tool shall look for an audio file from a previous task:

1. Does an **output** file of the needed type exists of a previous task (`chain_index = 1`)?
2. Does an **input** file of the needed type exists of a previous task (`chain_index = 1`)?
3. Does an **output** file of the needed type exists of a second previous task (`chain_index = 0`)?
4. Does an **input** file of the needed type exists of a second previous task (`chain_index = 0`)?
5. There are no IO for previous tasks (chain_index must be >= 0).

That is the logic behind the selection of IO using in the OCB.

## Status messages

As described earlier you need to output status messages as JSON string without newlines so that the OCB can read and interpret them.

```JSON
{
  "type": "object",
  "required": ["type", "body"],
  "properties": {
    "type": {
      "type": "string",
      "enum": ["status"]
    },
    "message": {
      "type": "string"
    },
    "body": {
      "type": "object",
      "properties": {
        "status": {
          "type": "string",
          "enum": ["processing", "success", "failed"]
        },
        "message": {
          "type": "string"
        },
        "progress": {
          "type": "number",
          "description": "Progress in the interval from 0 to 100 (rounded)."
        },
        "results": {
          "type": "array",
          "description": "Array of outputs. See JSON Schema for IO."
        }
      }
    }
  }
}
```

> [!IMPORTANT]
> Make sure to output status events as JSON strings without newline.
>
> - Only append the `results` if your tool finished processing and status is `success`.
> - If the processing failed output a status event of type `failed` before exiting with code 1.

## Testing a new tool

It's recommended to create a new OCB installation with SQLite seperated by the production server. Then copy your tool folder to the `plugins/tools` location. Start the octra-server and login to the web-backend as administrator. Go to `tools` and click on "install". The tool should be activated. Now you can create a tool configuration for the new tool and assign it to free tasks. As soon as the bot is free it runs the tools with the given parameters.
