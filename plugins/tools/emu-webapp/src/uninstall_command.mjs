import { Command } from '../lib/command.mjs';

export class UninstallCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async uninstall(args) {}
}
