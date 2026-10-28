import { Command } from '../lib/index.mjs';

export class RunCommand extends Command {
  constructor(globalConfig) {
    super(globalConfig);
  }

  async run(args) {
    this.logger.error("This is a web application that can't bew run automatically.");
    process.exit(1);
  }
}
