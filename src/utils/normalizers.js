function normalizeTextId(value) {
  if (value === null || value === undefined) {
    return null;
  }

  const normalized = String(value).trim();
  return normalized === "" ? null : normalized;
}

function normalizeNumericId(value) {
  const normalized = normalizeTextId(value);

  if (normalized === null) {
    return null;
  }

  if (!/^\d+$/.test(normalized)) {
    return normalized;
  }

  const withoutPadding = normalized.replace(/^0+/, "");
  return withoutPadding === "" ? "0" : withoutPadding;
}

function normalizeItemNumber(value) {
  return normalizeNumericId(value);
}

function applyNormalizer(type, value) {
  switch (type) {
    case "numericId":
      return normalizeNumericId(value);
    case "itemNumber":
      return normalizeItemNumber(value);
    case "textId":
      return normalizeTextId(value);
    default:
      return value;
  }
}

module.exports = {
  normalizeTextId,
  normalizeNumericId,
  normalizeItemNumber,
  applyNormalizer,
};
