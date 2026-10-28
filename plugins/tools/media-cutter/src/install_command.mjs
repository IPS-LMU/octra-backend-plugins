import chalk from 'chalk';
import { Command } from '../lib/command.mjs';

export class InstallCommand extends Command {
  constructor(globalConfig) {
    super(globalConfig);
  }

  async install(args) {
    this.logger.success(chalk.green('Successfully installed.'));
  }
}
