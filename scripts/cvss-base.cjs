// Use the pinned upstream calculator; do not substitute threat or environmental scores.
const fs = require('node:fs');
const {fromVector} = require(process.argv[2]);

function baseScore(vector) {
    const [version, ...metrics] = vector.split('/');
    const keys = metrics.map(part => part.split(':')[0]);
    const parsed = fromVector(vector);
    if (!['CVSS:3.1', 'CVSS:4.0'].includes(version)
        || keys.length !== new Set(keys).size || !parsed?.isBaseFullyDefined()) {
        throw new Error('invalid CVSS v3.1 or v4 vector');
    }
    const scores = parsed.calculateScores();
    return version === 'CVSS:4.0' ? scores.baseMetricsOnly : scores.base;
}

process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0, 'utf8')).map(baseScore)));
