import { Command } from './command.mjs';

export class InstallCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async install(args) {
    // TODO if the tool is a web-application that can be installed to the web folder, copy the web app data to that folder and do config changes
    console.log('Successfully installed.');
  }
}
