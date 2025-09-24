import { access, readFile } from 'node:fs/promises';
import { AnnotJSONConverter, PraatTableConverter, PraatTextgridConverter, SRTConverter, TextConverter,
  WebVTTConverter, WhisperJSONConverter } from '@octra/annotation';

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

export async function exists(path){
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
  return new Buffer(text).toString('base64');
}

export function base64ToString(text) {
  return new Buffer.from(text, 'base64').toString('utf-8');
}
