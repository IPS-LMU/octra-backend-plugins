import { Command } from './command.mjs';

export class UpdateCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async update(args) {
    const destination_path = args.destination_path;
  }
}
