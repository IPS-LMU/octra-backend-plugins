import {
  base64ToString,
  convertTranscript2AnnotJSON,
  cutAudio,
  findAudioFileInput,
  generateFileSequenceName,
  outputStatusEvent,
  parseJSONArgument,
  readAudioInfo,
  selectFile,
  stringToBase64,
} from './functions.mjs';
import fs from 'node:fs/promises';
import Path from 'node:path';
import { Command } from './command.mjs';

export class InstallCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async install(args) {
  }
}
