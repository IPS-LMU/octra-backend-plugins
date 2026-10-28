import { OAudiofile } from '@octra/media';
import { wait } from '@octra/utilities';
import fs from 'node:fs/promises';
import Path from 'node:path';
import { Command } from '../lib/command.mjs';
import { ScriptRunner, convertTranscript2AnnotJSON, findAudioFileInput, outputStatusEvent, parseJSONArgument, selectFile } from '../lib/index.mjs';
import { generateFileSequenceName } from './functions.mjs';

export class RunCommand extends Command {
  constructor(globalConfig) {
    super(globalConfig);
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
    const options = parseJSONArgument(args.options, 'options');
    const outputs = args.outputs ? parseJSONArgument(args.outputs, 'outputs') : undefined;
    const destination = args.temp_dir;
    const audioFile = findAudioFileInput(inputs, outputs, taskData.chain_index);
    const transcriptFile = selectFile(inputs, outputs, taskData.chain_index, function (io) {
      return !io.type.includes('audio');
    });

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

    try {
      const audioInfo = await this.readAudioInfo(audioFile.path);
      const audio = new OAudiofile();
      audio.name = audioFile.name;
      audio.type = audioFile.type;
      audio.sampleRate = audioInfo.sampleRate;
      audio.duration = audioInfo.duration;

      const convertToSeconds = (samples) => {
        return samples / audio.sampleRate;
      };

      const text = !transcriptFile.content
        ? await fs.readFile(transcriptFile.path, { encoding: 'utf8' })
        : this.base64ToString(transcriptFile.content);
      const result = convertTranscript2AnnotJSON(
        {
          name: transcriptFile.name,
          type: transcriptFile.type,
          encoding: 'utf-8',
          content: text,
        },
        audio,
      );

      if (!result?.levels || !result.levels.find((a) => a.type === 'SEGMENT')) {
        outputStatusEvent('failed', 0, 'Missing valid transcript.');
        await wait(5);
        process.exit(1);
      }

      let progress = 0;
      const level = result.levels.find((a) => a.type === 'SEGMENT');
      const results = [];

      const data = [];
      for (let i = 0; i < level.items.length; i++) {
        const segment = level.items[i];
        const segmentContent = segment.labels.find((a) => a.name.toLowerCase() !== 'Speaker')?.value ?? '';
        const matches = new RegExp(options.skipPartsWithContent).exec(segmentContent);

        if (options.skipPartsWithContent === '' || matches === null) {
          const start = convertToSeconds(segment.sampleStart);
          const duration = convertToSeconds(segment.sampleDur);
          const resultName = generateFileSequenceName(
            options.naming,
            audio,
            {
              num: i + 1,
              start: segment.sampleStart,
              duration: segment.sampleDur,
            },
            level.items.length,
          );
          await this.cutAudio(start, duration, audioFile.path, destination, resultName);
          progress = Math.ceil((i / level.items.length) * 100);
          results.push({
            name: resultName,
            path: Path.join(destination, resultName),
            type: audio.type,
          });

          if (options.data.textPerSequence) {
            const parsedName = Path.parse(resultName);
            results.push({
              name: `${parsedName.name}.txt`,
              type: 'text/plain',
              content: segmentContent ? this.stringToBase64(segmentContent) : '',
            });
          }

          data.push({
            fileName: resultName,
            sampleStart: segment.sampleStart,
            sampleDuration: segment.sampleDur,
            transcript: segmentContent,
          });

          outputStatusEvent('processing', progress, `Cutted segment ${i} from ${start} with dur ${duration}.`);
        } else {
          outputStatusEvent('processing', progress, `Skipped segment ${i}: Empty segment or silence regex match.`);
        }
      }

      if (data.length > 0 && options.data.overview.length > 0) {
        const parsedName = Path.parse(audio.name);

        if (options.data.overview.includes('JSON')) {

          results.push({
            name: `${parsedName.name}.json`,
            type: 'application/json',
            content: this.stringToBase64(
              JSON.stringify(
                {
                  meta: {
                    creationTime: new Date().toISOString(),
                    version: '1.0.0',
                    audioFile: {
                      name: audio.name,
                      sampleRate: audio.sampleRate,
                      duration: audio.duration,
                      precision: audioInfo.precision,
                      sampleEncoding: audioInfo.sampleEncoding,
                      bitRate: audioInfo.bitRate,
                    },
                  },
                  segments: data,
                },
                null,
                2,
              ),
            ),
          });
        }
        if (options.data.overview.includes('CSV')) {
          const header = 'Name\tFile\tSecondsStart\tSecondsDuration\tSampleStart\tSampleDuration\tSampleRate\tTranscript\n';
          const body = data
            .map((a) => [
              a.fileName,
              audio.name,
              a.sampleStart / audio.sampleRate,
              a.sampleDuration / audio.sampleRate,
              a.sampleStart,
              a.sampleDuration,
              audio.sampleRate,
              a.transcript,
            ])
            .map((a) => a.join('\t'))
            .join('\n');

          results.push({
            name: `${parsedName.name}.csv`,
            type: 'text/csv',
            content: this.stringToBase64(`${header}${body}`),
          });
        }
      }

      outputStatusEvent('success', 100, 'Finished', results);
    } catch (e) {
      this.logger.error(e);
      outputStatusEvent('failed', 0, `Error: ${e?.message ?? e}`);
    }
    await wait(3);
    process.exit(0);
  }

  async cutAudio(start, length, audioPath, destination, resultName) {
    const destinationPath = Path.join(destination, resultName);
    await ScriptRunner.run(`ffmpeg -ss ${start} -i "${audioPath}" -t ${length} -c copy "${destinationPath}"`);
  }

  async readAudioInfo(audioPath) {
    const soxInfo = await ScriptRunner.run(`sox --i "${audioPath}"`);
    const result = {
      name: '',
      channels: 1,
      sampleRate: 1,
      precision: '16-bit',
      duration: '',
      fileSize: '',
      bitRate: 0,
      sampleEncoding: '',
    };

    const regex = /(\w+(?: \w+)?) *: +(.*)/g;
    let matches = regex.exec(soxInfo);
    while (matches) {
      const attribute = matches[1];
      const value = matches[2];

      switch (attribute) {
        case 'Input File':
          result.name = value;
          break;
        case 'Channels':
          result.channels = Number(value);
          break;
        case 'Sample Rate':
          result.sampleRate = Number(value);
          break;
        case 'Precision':
          result.precision = value;
          break;
        case 'Duration':
          result.duration = value;
          break;
        case 'File Size':
          result.fileSize = value;
          break;
        case 'Bit Rate':
          result.bitRate = value;
          break;
        case 'Sample Encoding':
          result.sampleEncoding = value;
          break;
      }

      matches = regex.exec(soxInfo);
    }

    if (result.duration) {
      const parsed = /(([0-9]{2}):([0-9]{2}):([0-9]{2})\.([0-9]+))\s*=\s*([0-9]+) samples/g.exec(result.duration);
      if (parsed.length > 6) {
        result.duration = Number(parsed[6]);
      } else if (parsed.length > 1) {
        // no samples available
        const hours = Number(parsed[2]);
        const minutes = Number(parsed[3]);
        const seconds = Number(parsed[4]);
        const milliseconds = Number(parsed[5]);

        result.duration = hours * 60 * 60 + minutes * 60 + seconds + (milliseconds * result.sampleRate) / 1000;
      }
    }

    return result;
  }

  stringToBase64(text) {
    return new Buffer.from(text).toString('base64');
  }

  base64ToString(text) {
    return new Buffer.from(text, 'base64').toString('utf-8');
  }
}
