import { exec } from 'node:child_process';
import process from 'node:process';
import Path from 'node:path';
import {
  AnnotJSONConverter,
  PraatTableConverter,
  PraatTextgridConverter,
  SRTConverter,
  TextConverter,
  WebVTTConverter,
  WhisperJSONConverter,
} from '@octra/annotation';

export async function run(
  scriptPath,
  options = undefined,
  processCreatedCallback = () => {}
) {
  return new Promise((resolve, reject) => {
    let output = '';
    let error = '';

    const childProcess = exec(scriptPath, {
      env: { ...process.env, ...(options?.env ?? []) },
    });

    let pipeLine;
    if (childProcess) {
      processCreatedCallback(childProcess);
      // redirect inputs from parent to child
      if (options?.redirectStdin) {
        process.stdin.pipe(childProcess.stdin).on('error', (err) => {
          console.log(err);
        });
      }
      childProcess.stdin.on('data', (data) => {}); // hack to allow inputs to child

      childProcess.stdout.on('data', (data) => {
        output += data;

        if (options?.showOutput) {
          options.catchOutput(data);
        }
      });
      childProcess.stdout.on('error', (data) => {
        error += data;

        if (options?.showOutput) {
          options.catchError(data.message);
        }
      });

      childProcess.stderr.on('data', (data) => {
        error += data;

        if (options?.showOutput) {
          options.catchError(data);
        }
      });

      // what to do when the command is done
      childProcess.on('close', (code) => {
        if (pipeLine) {
          pipeLine.destroy();
        }
        if (code !== null && code !== 0 && error !== '') {
          reject(error);
        } else {
          resolve(output);
        }
      });
      // redirect inputs from parent to child
      if (options?.redirectStdin) {
        process.stdin.pipe(childProcess.stdin).on('error', (err) => {
          process.stdout.write(err?.message);
        });
      }
      childProcess.stdin.on('data', (data) => {}); // hack to allow inputs to child
    } else {
      if (pipeLine) {
        pipeLine.destroy();
      }
      reject("Can't run script.");
    }
  });
}

export function parseJSONArgument(argument, name) {
  try {
    return JSON.parse(argument);
  } catch (err) {
    throw new Error(`Can't parse ${name} argument`);
  }
}

export async function cutAudio(
  start,
  length,
  audioPath,
  destination,
  resultName
) {
  const destinationPath = Path.join(destination, resultName);
  await run(
    `ffmpeg -ss ${start} -i "${audioPath}" -t ${length} -c copy "${destinationPath}"`
  );
}

export async function readAudioInfo(audioPath) {
  const soxInfo = await run(`sox --i "${audioPath}"`);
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
    const parsed =
      /(([0-9]{2}):([0-9]{2}):([0-9]{2})\.([0-9]+))\s*=\s*([0-9]+) samples/g.exec(
        result.duration
      );
    if (parsed.length > 6) {
      result.duration = Number(parsed[6]);
    } else if (parsed.length > 1) {
      // no samples available
      const hours = Number(parsed[2]);
      const minutes = Number(parsed[3]);
      const seconds = Number(parsed[4]);
      const milliseconds = Number(parsed[5]);

      result.duration =
        hours * 60 * 60 +
        minutes * 60 +
        seconds +
        (milliseconds * result.sampleRate) / 1000;
    }
  }

  return result;
}

export function selectFile(inputs, outputs, currentTaskChainIndex, func) {
  const sort = (a, b) => {
    if (a.chain_index === b.chain_index) {
      return 0;
    }
    return a.chain_index > b.chain_index ? -1 : 1;
  };

  inputs.sort(sort);
  outputs.sort(sort);

  for (let i = currentTaskChainIndex; i >= 0; i--) {
    const filteredIs = inputs.filter((a) => a.chain_index === i);
    const filteredOs = outputs.filter((a) => a.chain_index === i);

    if (i < currentTaskChainIndex) {
      // find in outputs only for previous tasks
      for (const filteredO of filteredOs) {
        if (filteredO !== undefined && func(filteredO)) {
          return filteredO;
        }
      }
    }

    // check filteredIs
    for (const filteredI of filteredIs) {
      if (filteredI !== undefined && func(filteredI)) {
        return filteredI;
      }
    }
  }
  return undefined;
}

export function findAudioFileInput(inputs, outputs, currentTaskChainIndex) {
  return selectFile(inputs, outputs, currentTaskChainIndex, function (io) {
    return io.type.includes('audio');
  });
}

export function outputStatusEvent(status, progress, message, results) {
  const result = {
    type: 'status',
    message,
    body: {
      status,
      message,
      progress,
      results,
    },
  };

  console.log(JSON.stringify(result));
}

export function getFixedNumericString(num, lastNum) {
  const maxDigits = lastNum.toString().length;
  const currentDigits = num.toString().length;

  if (maxDigits > currentDigits) {
    return '0'.repeat(maxDigits - currentDigits) + num.toString();
  }
  return num.toString();
}

export function stringToBase64(text) {
  return new Buffer(text).toString('base64');
}

export function base64ToString(text) {
  return new Buffer.from(text, 'base64').toString('utf-8');
}

export function convertTranscript2AnnotJSON(transcriptFile, audioFile) {
  const converters = [
    new AnnotJSONConverter(),
    new WhisperJSONConverter(),
    new PraatTextgridConverter(),
    new PraatTableConverter(),
    new SRTConverter(),
    new WebVTTConverter(),
    new TextConverter(),
  ];

  for (const converter of converters) {
    const result = converter.import(transcriptFile, audioFile);
    if (result && result.annotjson) {
      return result.annotjson;
    }
  }
  return undefined;
}

export function generateFileSequenceName(
  schema,
  audioInfo,
  segment,
  numOfSegments
) {
  const extractedAudioName = {
    name: audioInfo.name.substring(0, audioInfo.name.lastIndexOf('.')),
    extension: audioInfo.name.substring(audioInfo.name.lastIndexOf('.')),
  };
  let result = schema.replace(/{{([^}]+)}}/g, (g0, g1) => {
    switch (g1) {
      case 'name':
        return extractedAudioName.name;
      case 'sequNumber':
        return getFixedNumericString(segment.num, numOfSegments);
      case 'sampleStart':
        return segment.start;
      case 'sampleDur':
        return segment.duration;
      case 'secondsStart':
        return (segment.start / audioInfo.sampleRate).toFixed(3);
      case 'secondsDur':
        return (segment.duration / audioInfo.sampleRate).toFixed(3);
    }
  });
  result += extractedAudioName.extension;
  return result;
}
