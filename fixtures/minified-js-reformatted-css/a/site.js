function summarizeReadings(samples, threshold) {
  const accepted = [];
  let total = 0;
  for (const sample of samples) {
    if (sample.verified && sample.level >= threshold) {
      accepted.push(sample.station);
      total += sample.level;
    }
  }
  accepted.sort();
  return { stations: accepted, mean: accepted.length ? total / accepted.length : 0 };
}
window.summarizeReadings = summarizeReadings;
