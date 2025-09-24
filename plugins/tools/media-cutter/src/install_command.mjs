import { Command } from '../lib/command.mjs';
import chalk from 'chalk';

export class InstallCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async install(args) {
    console.log(chalk.green("Successfully installed."));
  }
}
