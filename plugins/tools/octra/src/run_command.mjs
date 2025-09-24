import {
  findAudioFileInput,
  outputStatusEvent,
  parseJSONArgument,
  selectFile,
} from '../lib/functions.mjs';
import fs from 'node:fs/promises';
import { Command } from '../lib/command.mjs';

export class RunCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async run(args) {
    console.error('This is a webapplication that can\'t bew run automatically.');
    process.exit(1);
  }
}
