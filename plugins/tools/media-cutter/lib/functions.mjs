import { exec } from 'node:child_process';
import { access, readFile, writeFile } from 'node:fs/promises';
import process from 'node:process';
import { Logger } from './logger.mjs';
import {
  AnnotJSONConverter,
  PraatTableConverter,
  PraatTextgridConverter,
  SRTConverter,
  TextConverter,
  WebVTTConverter,
  WhisperJSONConverter,
} from '@octra/annotation';

export async function run(scriptPath, options = undefined, logger = new Logger(), processCreatedCallback = () => {}) {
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
          logger.verbose(err);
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

export function outputStatusEvent(status, progress, message, results, logger = new Logger()) {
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

export async function exists(path) {
  try {
    await access(path);
    return true;
  } catch (e) {
    return false;
  }
}

export async function readJSONFile(path) {
  try {
    const content = await readFile(path, { encoding: 'utf8' });
    const json = JSON.parse(content);
    return json;
  } catch (e) {
    return undefined;
  }
}

export async function writeJSONFile(path, content) {
  await writeFile(path, JSON.stringify(content, null, 2), { encoding: 'utf8' });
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

export function stringToBase64(text) {
  return new Buffer.from(text).toString('base64');
}

export function base64ToString(text) {
  return new Buffer.from(text, 'base64').toString('utf-8');
}
