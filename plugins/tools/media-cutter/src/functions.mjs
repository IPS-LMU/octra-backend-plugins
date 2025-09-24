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

export function getFixedNumericString(num, lastNum) {
  const maxDigits = lastNum.toString().length;
  const currentDigits = num.toString().length;

  if (maxDigits > currentDigits) {
    return '0'.repeat(maxDigits - currentDigits) + num.toString();
  }
  return num.toString();
}
