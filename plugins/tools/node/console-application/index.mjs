import { program } from 'commander';
import { InstallCommand, RunCommand, UninstallCommand, UpdateCommand } from './src/index.mjs';
import { readFile } from 'node:fs/promises';

const globalConfig = {};
process.chdir(import.meta.dirname);

async function main() {
  const indexConfig = JSON.parse(
    await readFile('index.conf.json', { encoding: 'utf-8' })
  );

  program
    .name('media-cutter')
    .description('Some description')
    .version(indexConfig.version);

  // command INSTALL
  program
    .command('install')
    .description('The OCB runs this command on installation.')
    .action(async (args) => {
      const command = new InstallCommand(globalConfig);
      await command.install(args);
    });

  // command RUN
  program
    .command('run')
    .description('The OCB bot runs this command with given task data.')
    .option(
      '--task <string>',
      'JSON object containing the task id and the chain index'
    )
    .option(
      '--options <string>',
      'JSON object containing options for a given tool configuration. The structure resembles the schema file you added to the tool folder'
    )
    .option(
      '--inputs <string>',
      'JSON array of input files for the current task. See JSON Format'
    )
    .option(
      '--outputs <string>',
      'JSON array of output files for the current task. See JSON Format'
    )
    .option(
      '--temp_dir <string>',
      'Absolute path to a temporary directory. If you need to generate files, you are allowed to save them here. The files are going to be moved later when the OCB retrieves the results.'
    )
    .action(async (args) => {
      const command = new RunCommand(globalConfig);
      await command.run(args);
    });

  // command UPDATE
  program
    .command('update')
    .description('The OCB runs this command on update.')
    .option(
      '--destination_path <string>',
      'Destination of a target folder the version should be upgraded to.'
    )
    .action(async (args) => {
      const command = new UpdateCommand(globalConfig);
      await command.update(args);
    });

  // command UNINSTALL
  program
    .command('uninstall')
    .description('The OCB runs this command on uninstallation.')
    .action(async (args) => {
      const command = new UninstallCommand(globalConfig);
      await command.uninstall(args);
    });

  program.parse();
}

main().catch((err) => {
  console.log('Error:');
  console.log(err.message);
});
