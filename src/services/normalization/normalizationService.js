const { NORMALIZATION_RULES } = require("../../config/normalization");
const { applyNormalizer } = require("../../utils/normalizers");
const dataLoaderService = require("../ingestion/dataLoaderService");

function normalizeRecord(entityKey, record) {
  const rules = NORMALIZATION_RULES[entityKey] || {};
  const normalized = {};

  for (const [fieldName, ruleType] of Object.entries(rules)) {
    normalized[fieldName] = applyNormalizer(ruleType, record[fieldName]);
  }

  return {
    raw: record,
    normalized,
  };
}

function normalizeDataset(entityKey, dataset) {
  return {
    ...dataset,
    normalizedRecords: dataset.records.map((record) =>
      normalizeRecord(entityKey, record)
    ),
  };
}

async function loadAllNormalizedDatasets() {
  const rawDatasets = await dataLoaderService.loadAllDatasets();

  return Object.fromEntries(
    Object.entries(rawDatasets).map(([entityKey, dataset]) => [
      entityKey,
      normalizeDataset(entityKey, dataset),
    ])
  );
}

async function getNormalizationSummary() {
  const datasets = await loadAllNormalizedDatasets();

  return Object.fromEntries(
    Object.entries(datasets).map(([entityKey, dataset]) => [
      entityKey,
      {
        folder: dataset.entity,
        recordCount: dataset.recordCount,
        normalizedFields: Object.keys(NORMALIZATION_RULES[entityKey] || {}),
      },
    ])
  );
}

module.exports = {
  normalizeRecord,
  normalizeDataset,
  loadAllNormalizedDatasets,
  getNormalizationSummary,
};
