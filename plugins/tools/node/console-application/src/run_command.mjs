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

export class RunCommand extends Command {
  config;

  constructor(config) {
    super(config);
    this.config = config;
  }

  async run(args) {
    if (!Object.keys(args).includes('task')) {
      console.error('Missing task information!');
      process.exit(1);
    }
    if (!Object.keys(args).includes('options')) {
      console.error('Missing options information!');
      process.exit(1);
    }
    if (!Object.keys(args).includes('inputs')) {
      console.error('Missing inputs information!');
      process.exit(1);
    }

    if (!Object.keys(args).includes('temp_dir')) {
      console.error('Missing temp_dir path!');
      process.exit(1);
    }

    const taskData = parseJSONArgument(args.task, 'task');
    const inputs = parseJSONArgument(args.inputs, 'inputs');
    let options = {
      naming: '{{name}}_{{sequNumber}}',
      skipPartsWithContent: '',
      data: {
        overview: ['JSON', 'textTable'],
        textPerSequence: true,
      },
    };
    options = parseJSONArgument(args.options, 'options');
    const outputs = args.outputs
      ? parseJSONArgument(args.outputs, 'outputs')
      : undefined;
    const destination = args.temp_dir;
    const audioFile = findAudioFileInput(inputs, outputs, taskData.chain_index);
    const transcriptFile = selectFile(
      inputs,
      outputs,
      taskData.chain_index,
      function (io) {
        return !io.type.includes('audio');
      }
    );

    if (!audioFile) {
      outputStatusEvent('failed', 0, 'Missing audio file!');
      await wait(5);
      process.exit(1);
    }

    if (!transcriptFile) {
      outputStatusEvent('failed', 0, 'Missing transcript file!');
      await wait(5);
      process.exit(1);
    }

    try {
      await fs.mkdir(destination, { recursive: true });
    } catch (err) {
      // ignore
    }

    const results = [];

    outputStatusEvent('success', 100, 'Finished', results);
  }
}
