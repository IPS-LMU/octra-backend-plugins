import { program } from 'commander';
import { readFile } from 'node:fs/promises';
import { Logger, LoggerOptions } from './lib/index.mjs';
import { InstallCommand, RunCommand, UninstallCommand, UpdateCommand } from './src/index.mjs';

const globalConfig = {
  logger: new Logger(),
};

async function main() {
  const indexConfig = JSON.parse(await readFile('index.conf.json', { encoding: 'utf-8' }));

  program
    .name('emu-webapp')
    .description("This wrapper allows to install Emu-webApp as tool to the OCB. It doesn't install the web application itself.")
    .option('-v, --verbose', 'Show console outputs while running commands', false)
    .option('-f, --outputFormat <string>', 'Format for console outputs. "shell” or "json".', 'shell')
    .version(indexConfig.version);

  // command INSTALL
  program
    .command('install')
    .requiredOption('--web_path <string>', 'Path to the folder for web apps. Only needed if serving web apps is enabled in the OCB.')
    .requiredOption('--api_url <string>', 'URL to the API')
    .description('The OCB runs this command on installation.')
    .action(async (options, cmd) => {
      const args = cmd.optsWithGlobals();
      globalConfig.logger = new Logger(
        new LoggerOptions({
          verbose: args.verbose,
          format: args.outputFormat,
        }),
      );
      const command = new InstallCommand(globalConfig);
      await command.install(args);
    });

  // command RUN
  program
    .command('run')
    .description('The OCB bot runs this command with given task data.')
    .requiredOption('--task <string>', 'JSON object containing the task id and the chain index')
    .option(
      '--options <string>',
      'JSON object containing options for a given tool configuration. The structure resembles the schema file you added to the tool folder',
    )
    .option('--inputs <string>', 'JSON array of input files for the current task. See JSON Format')
    .option('--outputs <string>', 'JSON array of output files for the current task. See JSON Format')
    .requiredOption(
      '--temp_dir <string>',
      'Absolute path to a temporary directory. If you need to generate files, you are allowed to save them here. The files are going to be moved later when the OCB retrieves the results.',
    )
    .option('--api_url <string>', 'URL to the API')
    .action(async (options, cmd) => {
      const args = cmd.optsWithGlobals();
      globalConfig.logger = new Logger(
        new LoggerOptions({
          verbose: args.verbose,
          format: args.outputFormat,
        }),
      );
      const command = new RunCommand(globalConfig);
      await command.run(args);
    });

  // command UPDATE
  program
    .command('update')
    .description('The OCB runs this command on update.')
    .requiredOption('--destination_path <string>', 'Destination of a target folder the version should be upgraded to.')
    .option('--api_url <string>', 'URL to the API')
    .requiredOption('--web_path <string>', 'Path to the folder for web apps. Only needed if serving web apps is enabled in the OCB.')
    .action(async (options, cmd) => {
      const args = cmd.optsWithGlobals();
      globalConfig.logger = new Logger(
        new LoggerOptions({
          verbose: args.verbose,
          format: args.outputFormat,
        }),
      );
      const command = new UpdateCommand(globalConfig);
      await command.update(args);
    });

  // command UNINSTALL
  program
    .command('uninstall')
    .description('The OCB runs this command on uninstallation. It does not remove the tool folder itself.')
    .action(async (options, cmd) => {
      const args = cmd.optsWithGlobals();
      globalConfig.logger = new Logger({
        verbose: args.verbose,
        format: args.outputFormat,
      });
      const command = new UninstallCommand(globalConfig);
      await command.uninstall(args);
    });

  program.parse();
}

main().catch((err) => {
  this.logger.error(err.message);
});
