const fs = require("fs/promises");
const path = require("path");
const { DATA_ROOT } = require("../../config/env");
const { DATASETS } = require("../../config/datasets");
const { parseJsonl } = require("../../utils/jsonl");

async function readEntityFolder(folderName) {
  const folderPath = path.join(DATA_ROOT, folderName);
  const entries = await fs.readdir(folderPath, { withFileTypes: true });

  const files = entries
    .filter((entry) => entry.isFile() && entry.name.endsWith(".jsonl"))
    .map((entry) => path.join(folderPath, entry.name))
    .sort();

  const records = [];

  for (const filePath of files) {
    const fileContents = await fs.readFile(filePath, "utf8");
    records.push(...parseJsonl(fileContents));
  }

  return {
    entity: folderName,
    fileCount: files.length,
    recordCount: records.length,
    records,
  };
}

async function loadAllDatasets() {
  const result = {};

  for (const [entityKey, folderName] of Object.entries(DATASETS)) {
    result[entityKey] = await readEntityFolder(folderName);
  }

  return result;
}

async function getDatasetSummary() {
  const datasets = await loadAllDatasets();

  return Object.fromEntries(
    Object.entries(datasets).map(([entityKey, dataset]) => [
      entityKey,
      {
        folder: dataset.entity,
        fileCount: dataset.fileCount,
        recordCount: dataset.recordCount,
      },
    ])
  );
}

module.exports = {
  readEntityFolder,
  loadAllDatasets,
  getDatasetSummary,
};
